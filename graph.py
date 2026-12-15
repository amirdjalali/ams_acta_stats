from pymongo import MongoClient
import os
import pandas as pd
import matplotlib.pyplot as plt
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.io as pio
from itertools import cycle
import query as que
import plot as plot
import draw_collaboration_map as collab
import config as c

def save_figure(fig, filename, 
                scale=c.DEFAULT_SCALE, 
                png=c.SAVE_PNG, 
                svg=c.SAVE_SVG, 
                use_cached=c.USE_CACHED_IMG,
                width=None,
                height=None,
                year=None):
    if use_cached:
        return True
    if png:
        print(f"Saving figure {filename} in PNG format...")
        fig.write_image(f"{c.OUT_DIR}/{c.PNG_DIR}/{filename}.png", scale=scale, width=width, height=height)
    if svg:
        print(f"Saving figure {filename} in SVG format...")
        fig.write_image(f"{c.OUT_DIR}/{c.PNG_DIR}/{filename}.svg", width=width, height=height)

def save_all_figures(figures_dict, 
                     scale=c.DEFAULT_SCALE, 
                     png=c.SAVE_PNG, 
                     svg=c.SAVE_SVG, 
                     use_cached=c.USE_CACHED_IMG,
                     width=None,
                     height=None,
                     year=None):
    
    for figure in figures_dict:
        save_figure(figure["fig"], 
                    figure["filename"], 
                    scale=scale, 
                    png=png, 
                    svg=svg, 
                    use_cached=use_cached, 
                    width=width, 
                    height=height,
                    year=year)

def map_subjects_or_structures(collection, type="subjects", df_map=None, name_map=None):
    print(f"Creating color and shape maps for {type}...")
    if type == "types":
        df = que.get_types(collection)
    if type == "projectacronym":
        df = que.get_funding_info(collection, param="projectacronym", start_year=2016, end_year=2025, get_all=True)
    else:
        df = que.get_subjects_or_structures(collection, type)
    
    if type == "subjects":
        df["cat"] = df["subject"].str.split("-").str[0]
    elif df_map is not None:
        df = (df.merge(df_map, left_on="structure", right_on="subjectid", how="left")
                        .drop(columns=["subjectid", "structure"])
        )
        df["name"] = df["name"].str.split(" - ").str[-1]
        df = df.rename(columns={"name": "cat"})
    elif type == "types" or type == "projectacronym":
        if type == "types":
            type = "type"
        else:
            df["projectacronym"] = df["projectacronym"].fillna("None")
        df = df.rename(columns={type: "cat"})
    df["cat"] = df["cat"].fillna("")
    categories = sorted(df["cat"].unique())
    # px.colors.qualitative.Plotly
    # px.colors.qualitative.Set1
    # px.colors.qualitative.Pastel
    # px.colors.qualitative.Dark24   # 24 colors, good for many categories
    # px.colors.qualitative.Light24  # 24 light colors
    if name_map:
        categories = [name_map.get(cat, cat) for cat in categories]
    colors = cycle(px.colors.qualitative.Plotly)
    shapes = cycle(["/", "\\", ".", "x", "+", "-", "|", ""])
    color_map = {
        cat: next(colors) for cat in categories
    }
    shape_map = {
        cat: next(shapes) for cat in categories
    }
    if type == "subject":
        ssd = sorted(df["subject"].unique())
        ssd_shape_map = {
            cat: shape_map[cat.split(" - ")] for cat in ssd
        }
        shape_map.update(ssd_shape_map)

    color_map.update({
        "Altro": "lightgrey",
        "Nessuno": "grey"
    })

    shape_map.update({
        "Altro": "/",
        "Nessuno": "/"
    })

    return color_map, shape_map

def save_md_report(figures_dict, report_filename="report.md", year=None):
    with open(report_filename, "w", encoding="utf-8") as r:
        r.write(f"# Report AMS Acta {year}\n")
        for figure in figures_dict:
            filename = figure["filename"]
            r.write(f"\n## {figure['title']}\n")
            r.write(f"![{filename}]({c.SVG_PATH}/{filename}.svg)\n\n")
            r.write(f"Scarica il file CSV: [{filename}.csv]({c.CSV_PATH}/{filename}.csv)\n")

def save_html_dashboard(figures_dict, dashboard_filename="dashboard.html", year=None):
    print("Writing html dashboard...")
    with open(dashboard_filename, "w", encoding="utf-8") as f:
        f.write("""
                <html>
                <head>
                <style>
                    body {
                        font-family: Arial, sans-serif;
                        margin: 40px;
                        background-color: #f9f9f9;
                    }
                    h1 {
                        font-size: 2em;
                        color: #333;
                        border-bottom: 2px solid #ccc;
                        padding-bottom: 10px;
                        margin-top: 40px;
                    }
                    h2 {
                        font-size: 1.5em;
                        color: #555;
                        margin-top: 30px;
                    }
                </style>
                </head>
                <body>
                """)
        for figure in figures_dict:
            filename = figure["filename"]
            fig = figure["fig"]
            f.write(f"<h1>{figure['title']}</h1>")
            f.write(fig.to_html(full_html=True, include_plotlyjs="cdn"))
            f.write(f"Scarica il file CSV: <a href='{c.CSV_PATH}/{filename}.csv' download>Download CSV</a><br>")
            f.write(f"Scarica l'immagine in formato: <a href='{c.PNG_PATH}/{filename}.png'>PNG</a> | <a href='{c.SVG_PATH}/{filename}.svg'>SVG</a>")
        f.write("</body></html>")

def create_plots(figures):

    #SUBJECTS_MAP = map_subjects_or_structures(collection, "subjects")
            
    start_years = [2016, 2020, 2023]

    subjects_and_structures = pd.read_csv("subject_structure_map.csv", 
                                            sep=";",
                                            quotechar='"', 
                                            encoding="utf-8",
                                            dtype={
                                                "subjectid": "str",
                                                "name": "str"
                                            })

    #types_torta = pd.read_csv("torta_tipologie.csv", encoding="utf-8")
    
    collection = que.connect_to_db("mongodb://localhost:27017/",  "admin", "amsacta_documenti")
    STRUCTURES_COLOR_MAP, STRUCTURES_PATTERN_MAP = map_subjects_or_structures(collection, type="structures", df_map=subjects_and_structures)
    PROJECTS_COLOR_MAP, PROJECTS_PATTERN_MAP = map_subjects_or_structures(collection, type="projectacronym")

    types = que.get_types(collection, collapse_types=True)

    TYPES_COLOR_MAP, TYPES_PATTERN_MAP = map_subjects_or_structures(collection, type="types", name_map=c.TYPE_LABEL_MAP)

    plot.pie_chart(types,
                param="type",
                threshold=0,
                color_map=TYPES_COLOR_MAP,
                pattern_map=TYPES_PATTERN_MAP,
                label_map=c.TYPE_LABEL_MAP,
                figures=figures)
    
    plot.histogram(types, 2016, 2025, 
                    color_map=TYPES_COLOR_MAP, 
                    pattern_map=TYPES_PATTERN_MAP,
                    add_labels=True,
                    label_map=c.TYPE_LABEL_MAP,
                    figures=figures)
    plot.grouped_histogram(df=types,
                            color_map=TYPES_COLOR_MAP,
                            pattern_map=TYPES_PATTERN_MAP,
                            add_labels=True,
                            label_map=c.TYPE_LABEL_MAP,
                            figures=figures)
    plot.histogram(types, 2016, 2025, 
                    type_filter=["dataset/software"],
                    color_map=TYPES_COLOR_MAP,
                    pattern_map=TYPES_PATTERN_MAP,
                    add_labels=True,
                    label_map=c.TYPE_LABEL_MAP,
                    figures=figures)
    plot.grouped_histogram(df=types,
                            type_filter=["dataset/software"],
                            color_map=TYPES_COLOR_MAP,
                            pattern_map=TYPES_PATTERN_MAP,
                            add_labels=True,
                            label_map=c.TYPE_LABEL_MAP,
                            figures=figures)
    sizes = que.get_filesize(collection)
    plot.size_histogram(sizes, min_year=2016, max_year=2025, figures=figures)
    plot.group_sizes(df=sizes, figures=figures)
    sizes_per_record = que.get_filesizes_per_dataset(collection)
    plot.size_histogram(sizes_per_record, 
                        min_year=2016,
                        max_year=2025,
                        param="median_dataset_size",
                        log_scale=False,
                        figures=figures)
    grouped_median_sizes = que.get_grouped_median_sizes(collection)
    plot.size_histogram(df=grouped_median_sizes,
                        param="median_dataset_size",
                        x_axis="year_range",
                        log_scale=False,
                        figures=figures)
    related = que.get_related_id(collection)
    related = related.rename(columns={"has_relatedid": "type"})
    related["type"] = related["type"].map({True: "ha un documento collegato", False: "non ha un documento collegato"})
    RELATED_COLOR_MAP ={
        "ha un documento collegato": "#AB63FA",
        "non ha un documento collegato": "#AB63FA"
    }
    RELATED_PATTERN_MAP ={
            "ha un documento collegato": "/",
            "non ha un documento collegato": ""
        }
    plot.histogram(related,
                    min_year=2016,
                    max_year=2025,
                    filename="relatedid",
                    color_map=RELATED_COLOR_MAP,
                    pattern_map=RELATED_PATTERN_MAP,
                    plot_order=["ha un documento collegato", "non ha un documento collegato"],
                    add_percentage=True,
                    figures=figures)
    plot.grouped_histogram(df=related,
                            filename="relatedid",
                            color_map=RELATED_COLOR_MAP,
                            pattern_map=RELATED_PATTERN_MAP,
                            add_percentage=True,
                            figures=figures)


    SUBJECTS_COLOR_MAP, SUBJECTS_PATTERN_MAP = map_subjects_or_structures(collection, type="subjects", df_map=subjects_and_structures)
    for start_year in start_years:
        end_year = start_year + 2 if start_year > 2016 else start_year + 3
        subjects = que.get_subjects_or_structures(collection)
        threshold = 5 if start_year > 2019 else 1
        plot.subject_chart(df=subjects,
                            param="subject",
                            threshold=threshold,
                            start_year=start_year,
                            end_year=end_year,
                            color_map=SUBJECTS_COLOR_MAP,
                            pattern_map=None,
                            figures=figures)

    for start_year in start_years:
        end_year = start_year + 2 if start_year > 2016 else start_year + 3
        #threshold = 1 if start_year == 2023 else 0
        structures = que.get_subjects_or_structures(collection, type="structures")
        plot.structures(df=structures, 
                        param="structure", 
                        threshold=0, 
                        min_year=start_year, 
                        max_year=end_year,
                        df_map=subjects_and_structures,
                        color_scheme=STRUCTURES_COLOR_MAP,
                        pattern_scheme=STRUCTURES_PATTERN_MAP,
                        figures=figures)
    
    for start_year in start_years:
        param = "projectacronym"
        end_year = start_year + 2 if start_year > 2016 else start_year + 3
        threshold = 1 if start_year < 2023 else 2
        projects = que.get_funding_info(collection, param, start_year, end_year, get_all=True)
        plot.funding_treemap(projects, 
                            param, 
                            start_year, 
                            end_year,
                            color_scheme=PROJECTS_COLOR_MAP,
                            pattern_scheme=PROJECTS_PATTERN_MAP,
                            threshold=threshold,
                            figures=figures)

    rors = collab.get_ror_ids(collection, "dataset", 2025, 2026)
    collab.plot_collaboration_map(rors, figures)

    related_none = que.get_funding_relatedid(collection, start_year=2023, end_year=2025, param="projectacronym")
    related_none = related_none.rename(columns={"has_relatedid": "type"})
    related_none["type"] = related_none["type"].map({True: "ha un documento collegato", False: "non ha un documento collegato"})
    print(related_none)
    plot.histogram(related_none,
                    min_year=2023,
                    max_year=2025,
                    filename="no_fund_relatedid",
                    color_map=RELATED_COLOR_MAP,
                    pattern_map=RELATED_PATTERN_MAP,
                    plot_order=["ha un documento collegato", "non ha un documento collegato"],
                    add_labels=True,
                    figures=figures)


if __name__ == "__main__":
    figures = []
    create_plots(figures)
    #save_all_figures(figures, scale=c.DEFAULT_SCALE, png=c.SAVE_PNG, svg=c.SAVE_SVG, use_cached=c.USE_CACHED_IMG, width=c.DEFAULT_WIDTH, height=c.DEFAULT_HEIGHT)
    save_md_report(figures, report_filename=f"report.md")
    save_html_dashboard(figures, dashboard_filename=f"dashboard.html")