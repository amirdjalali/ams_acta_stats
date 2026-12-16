from pymongo import MongoClient
import os
import config as c
import pandas as pd

def connect_to_db(client_url, db_name, collection_name):
    print("Connecting to MongoDB...")
    client = MongoClient()  # or your Atlas connection string
    db = client["admin"]
    collection = db["amsacta_documenti_20261203"]
    return collection

def get_subjects_or_structures(collection, type="subjects"):
    singular = type[:-1]
    if os.path.exists(f"{c.CACHE_DIR}/{type}.csv"):
        print(f"Loading cached {type} data...")
        df = pd.read_csv(f"{c.CACHE_DIR}/{type}.csv", 
                         encoding="utf-8",
                         dtype={
                             "year": int,
                             "count": int,
                             singular: str
                         })
        return df
    else:
        print(f"Querying {type} data from MongoDB...")
        pipeline = [
            {
                "$match": {
                     "type": { "$in": ["dataset", "software"] },
                    "datestamp": { "$exists": True, "$ne": None }
                }
            },
            {
                "$addFields": {
                    type: {
                        "$cond": {
                            "if": { "$isArray": f"${type}" },
                            "then": f"${type}",
                            "else": { "$concatArrays": [[f"${type}"]] }
                        }
                    }
                }
            },
            { "$unwind": f"${type}" },
            {
                "$group": {
                    "_id": {
                        "year": { "$year": { "$toDate": "$datestamp" } },
                        singular: { "$toString": f"${type}" }
                    },
                    "count": { "$sum": 1 }
                }
            },
            { "$sort": { "count": -1 } }
        ]

        results = list(collection.aggregate(pipeline))
        df = pd.json_normalize(results).astype({
            "count": int,
            "_id.year": int,
            f"_id.{singular}": str
        }).rename(columns={f"_id.{singular}": singular, "_id.year": "year"})
        df.to_csv(f"{c.CACHE_DIR}/{type}.csv", index=False, encoding="utf-8")
        return df

def get_types(collection, collapse_types=False):
    if os.path.exists(f"{c.CACHE_DIR}/types.csv"):
        print("Loading cached types data...")
        df = pd.read_csv(f"{c.CACHE_DIR}/types.csv", encoding="utf-8")
        return df
    else:
        print("Querying types data from MongoDB...")
        pipeline = [
            {
                "$match": {
                    "datestamp": { "$exists": True, "$ne": None },
                    "type": { "$exists": True, "$ne": None }
                }
            },
            {
                "$group": {
                    "_id": {
                        "year": { "$year": { "$toDate": "$datestamp" } },
                        "type": "$type"
                    },
                    "count": { "$sum": 1 }
                }
            },
            {
                "$sort": { "_id.year": 1, "count": -1 }
            }
        ]

        if collapse_types:
            pipeline.insert(1, {
                "$addFields": {
                    "type": {
                        "$switch": {
                            "branches": [
                                { "case": { "$in": ["$type", ["software", "dataset"]] }, "then": "dataset/software" },
                                { "case": { "$in": ["$type", ["preprint", "working_paper"]] }, "then": "preprint/working paper" }
                            ],
                            "default": "$type"
                        }
                    }
                }
            },)

        results = list(collection.aggregate(pipeline))
        df = pd.json_normalize(results).rename(columns={
            "_id.year": "year",
            "_id.type": "type"
        })
        df.to_csv(f"{c.CACHE_DIR}/types.csv", index=False, encoding="utf-8")

        return df

def get_filesize(collection):
    if os.path.exists(f"{c.CACHE_DIR}/filesizes.csv"):
        print("Loading cached filesizes data...")
        df = pd.read_csv(f"{c.CACHE_DIR}/filesizes.csv", encoding="utf-8")
        return df
    else:
        print("Querying filesizes data from MongoDB...")
        pipeline = [
            {
                "$match": {
                    "type": { "$in": ["dataset", "software"] },
                    "datestamp": { "$exists": True, "$ne": None }
                }
            },
            {
                "$unwind": "$documents"
            },
            {
                "$unwind": "$documents.files"
            },
            {
                "$group": {
                    "_id": {
                        "$year": {
                            "$toDate": "$datestamp"
                        }
                    },
                    "total_filesize": {
                        "$sum": "$documents.files.filesize"
                    }
                }
            },
            {
                "$sort": {
                    "_id": -1
                }
            }
        ]

        results = list(collection.aggregate(pipeline))
        df = pd.json_normalize(results).astype({
            "_id": "int64",
            "total_filesize": "int64"
        }).rename(columns={"_id": "year"}).sort_values("year", ascending=True)
        df.to_csv(f"{c.CACHE_DIR}/filesizes.csv", index=False, encoding="utf-8")
        return df

def get_filesizes_per_dataset(collection):
    if os.path.exists(f"{c.CACHE_DIR}/median_dataset_sizes.csv"):
        print("Loading cached median dataset sizes data...")
        df = pd.read_csv(f"{c.CACHE_DIR}/median_dataset_sizes.csv", encoding="utf-8")
        return df
    else:
        print("Querying median dataset sizes data from MongoDB...")
        pipeline = [
        {
                "$match": {
                    "type": { "$in": ["dataset", "software"] },
                    "datestamp": { "$exists": True, "$ne": None }
                }
            },
            {
                "$unwind": "$documents"
            },
            {
                "$unwind": "$documents.files"
            },
            {
                "$group": {     # sums individual files per record
                    "_id": {
                        "year": { "$year": { "$toDate": "$datestamp" } },
                        "record": "$_id"
                    },
                    "total_filesize": { "$sum": "$documents.files.filesize" }
                }
            },
            {
                "$group": {     # calculates median across records per year
                    "_id": "$_id.year",
                    "median_dataset_size": { "$median": { "input": "$total_filesize", "method": "approximate" } }
                }
            },
            {
                "$sort": { "_id": 1 }
            }
        ]

        results = list(collection.aggregate(pipeline))
        df = pd.json_normalize(results).astype({
            "_id": "int64",
            "median_dataset_size": "int64"
        }).rename(columns={"_id": "year"}).sort_values("year", ascending=True)
        df.to_csv(f"{c.CACHE_DIR}/median_dataset_sizes.csv", index=False, encoding="utf-8")

        pipeline_check2 = [
            {
                "$match": {
                    "type": "dataset",
                    "datestamp": { "$exists": True, "$ne": None }
                }
            },
            {
                "$unwind": "$documents"
            },
            {
                "$unwind": "$documents.files"
            },
            {
                "$group": {
                    "_id": {
                        "year": { "$year": { "$toDate": "$datestamp" } },
                        "record": "$_id"
                    },
                    "total_filesize": { "$sum": "$documents.files.filesize" }
                }
            },
            {
                "$group": {
                    "_id": "$_id.year",
                    "median": { "$median": { "input": "$total_filesize", "method": "approximate" } },
                    "avg": { "$avg": "$total_filesize" },
                    "min": { "$min": "$total_filesize" },
                    "max": { "$max": "$total_filesize" },
                    "count": { "$sum": 1 }
                }
            },
            { "$sort": { "_id": 1 } }
        ]

        print(list(collection.aggregate(pipeline_check2)))

        return df

def get_grouped_median_sizes(collection, bins=None):
    if bins is None:
        bins = [2016, 2020, 2023, 2026]
    range_labels = [f"{bins[i]}-{bins[i+1]-1}" for i in range(len(bins)-1)]
    years = "_".join(range_labels)
    if os.path.exists(f"{c.CACHE_DIR}/median_dataset_sizes_{years}.csv"):
        print(f"Loading cached grouped median dataset sizes data for {years}...")
        df = pd.read_csv(f"{c.CACHE_DIR}/median_dataset_sizes_{years}.csv", encoding="utf-8")
        return df
    else:
        print(f"Querying grouped median dataset sizes data for {years}...")
        branches = []
        for i in range(len(bins) - 1):
            branches.append({
                "case": { "$and": [
                    { "$gte": ["$_id.year", bins[i]] },
                    { "$lt": ["$_id.year", bins[i+1]] }
                ]},
                "then": range_labels[i]  # ← use same label
            })

        pipeline = [
            {
                "$match": {
                    "type": { "$in": ["dataset", "software"] },
                    "datestamp": { "$exists": True, "$ne": None }
                }
            },
            {
                "$unwind": "$documents"
            },
            {
                "$unwind": "$documents.files"
            },
            {
                "$group": {
                    "_id": {
                        "year": { "$year": { "$toDate": "$datestamp" } },
                        "record": "$_id"
                    },
                    "total_filesize": { "$sum": "$documents.files.filesize" }
                }
            },
            {
                "$addFields": {
                    "year_range": {
                        "$switch": {
                            "branches": branches,
                            "default": "$REMOVE"
                        }
                    }
                }
            },
            {
                "$group": {
                    "_id": "$year_range",
                    "median_dataset_size": { "$median": { "input": "$total_filesize", "method": "approximate" } }
                }
            },
            {
                "$sort": { "_id": 1 }
            }
        ]

        results = list(collection.aggregate(pipeline))
        df = pd.json_normalize(results).astype({
            "_id": str,
            "median_dataset_size": "int64"
        }).rename(columns={"_id": "year_range"}).sort_values("year_range", ascending=True)
        df.to_csv(f"{c.CACHE_DIR}/median_dataset_sizes_{years}.csv", index=False, encoding="utf-8")
        return df

def get_funding_info(collection, param, start_year, end_year, get_all=False):
    """
    Get funding info for a specific parameter and year range.
    If get_all is True, include all records regardless of the parameter value.
    """
    if os.path.exists(f"{c.CACHE_DIR}/{param}_funding_info_{start_year}_{end_year}.csv"):
        print(f"Loading cached funding info data for {param}, {start_year}-{end_year}...")
        df = pd.read_csv(f"{c.CACHE_DIR}/{param}_funding_info_{start_year}_{end_year}.csv", encoding="utf-8")
        return df
    else:
        print(f"Querying funding info data for {param}, {start_year}-{end_year}...")
        start_date=f"{start_year}-01-01"
        end_date=f"{end_year+1}-01-01"
        if get_all:
            pipeline = [
                {
                    "$match": {
                        "datestamp": {
                            "$gt": start_date,
                            "$lt": end_date
                        },
                        "type": { "$in": ["dataset", "software"] }
                    }
                },
                {
                    "$addFields": {
                        param: {
                            "$cond": {
                                "if": { "$in": [f"${param}", [None, "", "None"]] },
                                "then": "None",
                                "else": f"${param}"
                            }
                        }
                    }
                },
                {
                    "$project": { 
                        param: 1,
                        "fundingprogramme": 1,
                        "_id": 0
                    }
                },
                {
                    "$group": {
                        "_id": {
                            "param": f"${param}",
                            "fundingprogramme": "$fundingprogramme",
                        },
                        "count": {
                            "$sum": 1
                        }
                    }
                },
                {
                    "$sort": {
                        "count": -1
                    }
                }
            ]
        else:        
            pipeline = [
                {
                    "$match": {
                        "type": { "$in": ["dataset", "software"] },
                        "datestamp": { "$gt": start_date, "$lt": end_date },
                        "$or": [
                            { param: { "$exists": False } },
                            { param: { "$in": [None, "None", ""] } }
                        ]
                    }
                },
                {
                    "$group": {
                        "_id": {
                            "param": f"${param}",
                            "fundingprogramme": { "$ifNull": ["$fundingprogramme", "None"] }
                        },
                        "count": { "$sum": 1 }
                    }
                },
                {
                    "$sort": { "count": -1 }
                }
            ]

        results = list(collection.aggregate(pipeline))
        df = pd.json_normalize(results).rename(
            columns={"_id.param": param, "_id.fundingprogramme": "fundingprogramme"}
        )

        df[param] = df[param].fillna("Nessuno").astype(str).replace("None", "Nessuno")
        df["fundingprogramme"] = (df["fundingprogramme"]
                                  .fillna("Nessuno")
                                  .astype(str)
                                  .replace("None", "Nessuno")
        )

        df.to_csv(f"{c.CACHE_DIR}/{param}_funding_info_{start_year}_{end_year}.csv", index=False, encoding="utf-8")
        return df

def get_funding_relatedid(collection, start_year, end_year, param="projectacronym"):
    if os.path.exists(f"{c.CACHE_DIR}/no_{param}_relatedid_{start_year}_{end_year}.csv"):
        print(f"Loading data for datasets and softwares without {param} for {start_year}-{end_year}...")
        df = pd.read_csv(f"{c.CACHE_DIR}/no_{param}_relatedid_{start_year}_{end_year}.csv", encoding="utf-8")
        return df
    else:
        print(f"Querying data for datasets and softwares without {param} for {start_year}-{end_year}...")
        start_date = f"{start_year}-01-01"
        end_date = f"{end_year+1}-01-01"
        pipeline = [
            {
                "$match": {
                    "type": { "$in": ["dataset", "software"] },
                    "datestamp": { "$gt": start_date, "$lt": end_date },
                    "$and": [
                        { "$or": [
                            { param: { "$exists": False } },
                            { param: { "$in": [None, "None", ""] } }
                        ]},
                        { "$or": [
                            { "fundingprogramme": { "$exists": False } },
                            { "fundingprogramme": { "$in": [None, "None", ""] } }
                        ]}
                    ]
                }
            },
            {
                "$group": {
                    "_id": {
                        "year": { "$year": { "$toDate": "$datestamp" } },
                        "relatedid": {
                            "$cond": {
                                "if": { "$gt": [{ "$size": { "$ifNull": ["$relatedid", []] } }, 0] },
                                "then": True,
                                "else": False
                            }
                        }
                    },
                    "count": { "$sum": 1 }
                }
            },
            {
                "$sort": { "_id.year": 1 }
            }
        ]
        results = list(collection.aggregate(pipeline))
        df = pd.json_normalize(results).rename(columns={"_id.relatedid": "has_relatedid", "_id.year": "year"})
        df.to_csv(f"{c.CACHE_DIR}/no_{param}_relatedid_{start_year}_{end_year}.csv", index=False, encoding="utf-8")
        return df

def get_creators(collection, start_year, end_year):
    if os.path.exists(f"{c.CACHE_DIR}/creators_{start_year}_{end_year}.csv"):
        print(f"Loading cached creators data for {start_year}-{end_year}...")
        df = pd.read_csv(f"{c.CACHE_DIR}/creators_{start_year}_{end_year}.csv", encoding="utf-8")
        return df
    else:
        print(f"Querying creators data for {start_year}-{end_year}...")
        start_date=f"{start_year}-01-01"
        end_date=f"{end_year+1}-01-01"
        pipeline = [
            {
                "$match": {
                    "datestamp": {
                        "$gt": start_date,
                        "$lt": end_date
                    },
                    "type": { "$in": ["dataset", "software"] },
                    "creators": { "$exists": True, "$ne": None }
                }
            },
            {
                "$unwind": "$creators"
            },
            {
                "$group": {
                    "_id": {
                        "family": "$creators.name.family",
                        "given": "$creators.name.given"
                    },
                    "count": { "$sum": 1 }
                }
            },
            {
                "$sort": { "count": -1 }
            }
        ]

        results = list(collection.aggregate(pipeline))
        df = pd.json_normalize(results).rename(columns={
            "_id.family": "family",
            "_id.given": "given"
        })
        df.to_csv(f"{c.CACHE_DIR}/creators_{start_year}_{end_year}.csv", index=False, encoding="utf-8")
        return df

def get_related_id(collection):
    if os.path.exists(f"{c.CACHE_DIR}/related_ids.csv"):
        print("Loading cached related IDs data...")
        df = pd.read_csv(f"{c.CACHE_DIR}/related_ids.csv", encoding="utf-8")
        return df
    else:
        print("Querying related IDs data from MongoDB...")
        pipeline = [
            {
                "$match": {
                    "type": { "$in": ["dataset", "software"] },
                    "datestamp": { "$exists": True, "$ne": None }
                }
            },
            {
                "$group": {
                    "_id": {
                        "year": { "$year": { "$toDate": "$datestamp" } },
                        "has_relatedid": {
                            "$cond": {
                                "if": { "$gt": [{ "$size": { "$ifNull": ["$relatedid", []] } }, 0] },
                                "then": True,
                                "else": False
                            }
                        }
                    },
                    "count": { "$sum": 1 }
                }
            },
            {
                "$sort": { "_id.year": 1 }
            }
        ]

        results = list(collection.aggregate(pipeline))
        df = pd.json_normalize(results).rename(columns={
            "_id.year": "year",
            "_id.has_relatedid": "has_relatedid"
        })
        df.to_csv(f"{c.CACHE_DIR}/related_ids.csv", index=False, encoding="utf-8")
        return df

if __name__ == "__main__":

    collection = connect_to_db("mongodb://localhost:27017/",  "admin", "amsacta_documenti")
