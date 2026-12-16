import pandas as pd
import graph
import query as que
import config as c
import plot
import draw_collaboration_map as collab


def create_plots(year, figures):

    subjects_and_structures = pd.read_csv("subject_structure_map.csv", 
                            quotechar='"', 
                            encoding="utf-8",
                            dtype={
                                "subjectid": "str",
                                "name": "str",
                                "parent_id": "str"
                            },
                            keep_default_na=False)

    print(subjects_and_structures)

    collection = que.connect_to_db("mongodb://localhost:27017/",  "admin", "amsacta_documenti")

    STRUCTURES_COLOR_MAP, STRUCTURES_PATTERN_MAP = graph.map_subjects_or_structures(collection, type="structures", df_map=subjects_and_structures)
    PROJECTS_COLOR_MAP, PROJECTS_PATTERN_MAP = graph.map_subjects_or_structures(collection, type="projectacronym")

    types = que.get_types(collection, collapse_types=False)
    
    TYPES_COLOR_MAP, TYPES_PATTERN_MAP = graph.map_subjects_or_structures(collection, type="types", name_map=c.TYPE_LABEL_MAP)

    plot.pie_chart(types,
        param="type",
        start_year=year,
        end_year=year,
        threshold=0,
        color_map=TYPES_COLOR_MAP,
        pattern_map=TYPES_PATTERN_MAP,
        label_map=c.TYPE_LABEL_MAP,
        figures=figures)

    plot.histogram(types, 
        min_year=2016,
        max_year=year,
        color_map=TYPES_COLOR_MAP, 
        pattern_map=TYPES_PATTERN_MAP,
        add_labels=True,
        label_map=c.TYPE_LABEL_MAP,
        figures=figures)

    plot.histogram(types, 2016, year, 
        type_filter=["dataset", "software"],
        collapse_all=False,
        color_map=TYPES_COLOR_MAP,
        pattern_map=TYPES_PATTERN_MAP,
        add_labels=True,
        label_map=c.TYPE_LABEL_MAP,
        figures=figures)

    sizes = que.get_filesize(collection)

    plot.size_histogram(sizes, min_year=2016, max_year=year, figures=figures)

    sizes_per_record = que.get_filesizes_per_dataset(collection)
    plot.size_histogram(sizes_per_record, 
        min_year=2016,
        max_year=year,
        param="median_dataset_size",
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
                    max_year=year,
                    filename="relatedid",
                    color_map=RELATED_COLOR_MAP,
                    pattern_map=RELATED_PATTERN_MAP,
                    plot_order=["ha un documento collegato", "non ha un documento collegato"],
                    add_percentage=True,
                    figures=figures)

    SUBJECTS_COLOR_MAP, SUBJECTS_PATTERN_MAP = graph.map_subjects_or_structures(collection, type="subjects", df_map=subjects_and_structures)

    
    subjects = que.get_subjects_or_structures(collection)
    plot.subject_chart(df=subjects,
        param="subject",
        start_year=year,
        end_year=year,
        color_map=SUBJECTS_COLOR_MAP,
        pattern_map=None,
        names_map=subjects_and_structures,
        figures=figures)

    structures = que.get_subjects_or_structures(collection, type="structures")
    plot.structures(df=structures, 
        param="structure", 
        threshold=0, 
        min_year=year, 
        max_year=year,
        df_map=subjects_and_structures,
        color_scheme=STRUCTURES_COLOR_MAP,
        pattern_scheme=STRUCTURES_PATTERN_MAP,
        figures=figures)    

    projects = que.get_funding_info(collection, "projectacronym", year, year, get_all=True)
    plot.funding_treemap(projects, 
        param="projectacronym", 
        min_year=year, 
        max_year=year,
        threshold=0,
        color_scheme=PROJECTS_COLOR_MAP,
        pattern_scheme=PROJECTS_PATTERN_MAP,
        figures=figures)

    rors = collab.get_ror_ids(collection, "dataset", year, year)
    collab.plot_collaboration_map(rors, figures)

if __name__ == "__main__":

    figures = []
    year = 2026
    create_plots(year, figures)
    graph.save_all_figures(figures, 
                           scale=c.DEFAULT_SCALE, 
                           png=c.SAVE_PNG, 
                           svg=c.SAVE_SVG, 
                           use_cached=c.USE_CACHED_IMG, 
                           width=c.DEFAULT_WIDTH, 
                           height=c.DEFAULT_HEIGHT, 
                           year=year)
    graph.save_md_report(figures, report_filename=f"report_{year}.md", year=year)
    graph.save_html_dashboard(figures, dashboard_filename=f"dashboard_{year}.html", year=year)