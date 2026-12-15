import plotly.express as px
import config as c
import pandas as pd

def subject_chart(df, param, 
                       threshold=0, 
                       start_year=None, 
                       end_year=None, 
                       color_map=None, 
                       pattern_map=None,
                       names_map=None,
                       figures=[]):
    print(f"Plotting subject chart for {param}, {start_year}-{end_year}...")
    date_list = range(start_year, end_year+1)
    df = df.loc[df["year"].isin(date_list)]

    if names_map is not None:
        df = df.merge(names_map, how="left", left_on="subject", right_on="subjectid")
        df["subject"] = df["name"].str.split(" ").str[0]
        print(df)


    df["macro_sector"] = df.apply(lambda row: row.subject.split("-")[0], axis=1)
    counts_macro_sectors = df.groupby("macro_sector")["count"].sum()
    counts_subjects = df.groupby("subject")["count"].sum()

    macro_sectors_dict = counts_macro_sectors.to_dict()
    subjects_dict = counts_subjects.to_dict()
    df_clean = df.copy()
    # remove macro_sector if count < min
    df_clean["macro_sector"] = [label if macro_sectors_dict[label] > threshold else "Altro" for label in df["macro_sector"]]
    # remove also subject if macro sector is other
    df_clean.loc[df_clean["macro_sector"] == "Altro", "subject"] = "Altro"
    # remove subject is subject count is lesser than min
    df_clean["subject"] = [label if subjects_dict.get(label, 0) > threshold else "Altro" for label in df_clean["subject"]]
    title=f"Subjects distribution, {start_year}-{end_year} (threshold: {threshold})"
    fig = px.sunburst(df_clean, 
                       path=["macro_sector", "subject"], 
                       values="count",
                       color="macro_sector",
                       color_discrete_map=color_map
            )
    fig = apply_global_patterns(fig, pattern_map) if pattern_map else fig
    #fig2.show()  # opens in browser
    filename = f"{param}_{start_year}-{end_year}" + ("_no-pattern" if not pattern_map else "")
    df_clean.to_csv(f"{c.OUT_DIR}/{c.CSV_DIR}/{filename}.csv", index=False, encoding="utf-8")
    #save_figure(fig, filename)
    figures.append({
                    "filename": filename,
                    "fig": fig,
                    "title": title
                })
    return fig, filename

def pie_chart(df, param, 
                start_year=2016, 
                end_year=2025, 
                threshold=0, 
                color_map=None, 
                pattern_map=None,
                label_map=None,
                figures=[]):
    df_filtered = df[df["year"].isin(range(start_year, end_year+1))]
    df_grouped = df_filtered.groupby(param)["count"].sum().reset_index()
    print(f"Plotting simple subject chart for {param}...")
    title=f"{param} distribution, {start_year}-{end_year}"
    if label_map:
        df_grouped[param] = df_grouped[param].map(label_map).fillna(df_grouped[param])

    fig = px.pie(
        df_grouped,
        names=param,
        values="count",
        color=param,
        color_discrete_map=color_map
    )
    
    fig.update_traces(
        textposition="outside",
        textinfo="percent",
        texttemplate="%{percent:.1%}",
        marker=dict(
            pattern=dict(
                shape=[pattern_map[cat] for cat in df_grouped[param]],
                solidity=0.1,
                fgcolor="black",  # pattern color
                bgcolor=[color_map[cat] for cat in df_grouped[param]]  # background color
            )
        )
    )

    filename = f"pie_{param}_{start_year}-{end_year}"
    df.to_csv(f"{c.OUT_DIR}/{c.CSV_DIR}/{filename}.csv", index=False, encoding="utf-8")
    figures.append({
        "filename": filename,
        "fig": fig,
        "title": title
    })
    return fig, filename

def simple_subject_chart(df, param, threshold=0, start_year=None, end_year=None, figures=[]):
    print(f"Plotting simple subject chart for {param}, {start_year}-{end_year}...")
    df = df[df["year"].between(start_year, end_year)].copy()
    df["macro_sector"] = df["subject"].str.split("-").str[0]

    counts = df.groupby("macro_sector", as_index=False)["count"].sum()

    # lump sectors at or below the threshold into "other"
    counts.loc[counts["count"] <= threshold, "macro_sector"] = "other"
    counts = counts.groupby("macro_sector", as_index=False)["count"].sum()
    title=f"Macro Sectors Distribution, {start_year}-{end_year}"
    fig = px.pie(
        counts,
        names="macro_sector",
        values="count"
    )

    filename = f"simple_{param}_{start_year}-{end_year}"
    counts[["macro_sector", "count"]].to_csv(f"{c.OUT_DIR}/{c.CSV_DIR}/{filename}.csv", index=False, encoding="utf-8")
    #save_figure(fig, filename)
    figures.append({
            "filename": filename,
            "fig": fig,
            "title": title
        })
    return fig, filename

def size_histogram(df, min_year=None, 
                        max_year=None, 
                        param="total_filesize", 
                        x_axis="year", 
                        log_scale=True,
                        figures=[]):
    print(f"Plotting size histogram for {param}, {min_year}-{max_year}...")
    if min_year and max_year:
        df_filtered = df[(df["year"] >= min_year) & (df["year"] <= max_year)]
    else:
        df_filtered = df
    if param == "total_filesize":
        div = 3
        unit = "GB"
    else:
        div = 2
        unit = "MB"
    df_filtered[param] = df_filtered[param] / (1024 ** div)
    title=f"{param} by {x_axis} ({unit})" + (", log scale" if log_scale else "")
    fig = px.histogram(
        df_filtered,
        x=df_filtered[x_axis].astype(str),
        y=param,
        log_y=log_scale,
        color_discrete_sequence=["#AB63FA"],
        pattern_shape_sequence=["x"],
        text_auto=".1f"
    )

    if log_scale:
        fig.update_yaxes(
            title_text="",        # remove y axis label
            tickmode="array",
            tickvals=[.001, .01, .1, 1, 10, 100, 1000, 10000]
        )
    else:
        fig.update_yaxes(title_text=None)

    fig.update_xaxes(title_text=None)
    fig.update_layout(legend=dict(
                        orientation="h",
                        yanchor="top",
                        y=-.15,
                        xanchor="right",
                        x=1
                    ))
       
    filename = f"{param}_{min_year}-{max_year}"
    df_filtered.to_csv(f"{c.OUT_DIR}/{c.CSV_DIR}/{filename}.csv", index=False, encoding="utf-8")
    #save_figure(fig, filename)
    figures.append({
                "filename": filename,
                "fig": fig,
                "title": title
            })
    return fig, filename

def group_sizes(df, start_years=[2016, 2020, 2023, 2026], param="total_filesize", figures=[]):
    bins = sorted(start_years)
    labels = [f"{s}-{e - 1}" for s, e in zip(bins[:-1], bins[1:])]
    label_string = ", ".join(labels)
    print(f"Plotting grouped sizes for {labels}...")
    df_filtered = df[(df["year"] >= bins[0]) & (df["year"] < bins[-1])].copy()
    df_filtered[param] = df_filtered[param] / (1024 ** 3)  # bytes -> GB

    df_filtered["year_range"] = pd.cut(    # labels the rows according to the bin values, excluding the right value
        df_filtered["year"], bins=bins, labels=labels, right=False
    )

    df_grouped = (  # groups the values by year_range
        df_filtered
        .groupby("year_range", observed=False, as_index=False)[param]
        .sum()
    )

    title=f"{param} by year range, {label_string} (GB, log scale)"

    fig = px.bar(
        df_grouped,
        x="year_range",
        y=param,
        log_y=True,
        color_discrete_sequence=["#AB63FA"],
        pattern_shape_sequence=["x"],
        text_auto=".1f"
    )
    fig.update_xaxes(title_text=None)
    fig.update_yaxes(
        title_text="",
        tickmode="array",
        tickvals=[.001, .01, .1, 1, 10, 100, 1000, 10000],
    )

    filename = f"{param}_"
    for label in labels:
        filename += label + "_"
    df_grouped.to_csv(f"{c.OUT_DIR}/{c.CSV_DIR}/{filename}.csv", index=False, encoding="utf-8")
    #save_figure(fig, filename)
    figures.append({
                    "filename": filename,
                    "fig": fig,
                    "title": title
                })
    return fig, filename

def histogram(df, min_year=0, 
                   max_year=9999, 
                   type_filter=None, 
                   filename="documents",
                   param="count",
                   collapse_all=True,
                   color_map=None,
                   pattern_map=None,
                   plot_order=[None],
                   add_labels=False,
                   add_percentage=False,
                   label_map=None,
                   figures=[]):
    
    print(f"Plotting {filename} histogram for {min_year}-{max_year}...")
    df_filtered = df[(df["year"] >= min_year) & (df["year"] <= max_year)]
    filter_string = ""
    type_name = ""
    if type_filter:
        if isinstance(type_filter, str):
            type_filter = [type_filter]
        for filter in type_filter:
            filter_string += filter + "_"
        df_filtered = df_filtered[df_filtered["type"].isin(type_filter)]
        if collapse_all:
            # relabel every selected type as the first one
            type_name = type_filter[0]
            for name in type_filter[1:]:
                type_name += " and " + name
            df_filtered["type"] = type_name
            if color_map:
                color_map[type_name] = color_map.get(type_filter[0])
            if pattern_map:
                pattern_map[type_name] = pattern_map.get(type_filter[0])
    
    title=f"{filename} by year, {min_year}-{max_year}" + (f" — {type_name}" if type_name else "")

    if label_map:
        df_filtered["type"] = df_filtered["type"].map(label_map).fillna(df_filtered["type"])
    
    fig = px.bar(
        df_filtered,
        x=df_filtered["year"].astype(int).astype(str),
        y=param,
        color_discrete_map=color_map,
        pattern_shape_map=pattern_map,
        color="type",
        pattern_shape="type",
        barmode="stack",
        category_orders={"type": plot_order},

        )

    if add_percentage:
        totals_pct = df_filtered.groupby("year")[param].sum().reset_index()
        totals_pct = totals_pct.rename(columns={param: "total"})
        df_filtered = df_filtered.merge(totals_pct, on="year")
        df_filtered["percentage"] = (df_filtered[param] / df_filtered["total"] * 100).round(1)
        
        fig = px.bar(
            df_filtered,
            x=df_filtered["year"].astype(int).astype(str),
            y=param,
            color_discrete_map=color_map,
            pattern_shape_map=pattern_map,
            color="type",
            pattern_shape="type",
            barmode="stack",
            category_orders={"type": plot_order},
            text=df_filtered["percentage"].apply(lambda x: f"{x}%")
        )
        fig.update_traces(textposition="inside", textfont=dict(color="white"))

    if add_labels:
        totals = df_filtered.groupby("year")[param].sum().reset_index().sort_values("year")
        totals["type"] = "total"
        
        fig.add_scatter(
            x=totals["year"].astype(int).astype(str),
            y=totals[param],
            text=totals[param],
            mode="text",
            textposition="top center",
            showlegend=False
        )

    fig.update_xaxes(title_text=None)
    fig.update_yaxes(range=[0, None],
                     title_text=None)

    unique_categories = df_filtered["type"].nunique()

    fig.update_layout(legend=dict(
                    orientation="h",
                    yanchor="top",
                    y=-.15,
                    xanchor="right",
                    x=1
                ),
                showlegend=True if unique_categories > 1 else False
        )
    
    filename = f"{filename}_{min_year}-{max_year}" + (f"_{filter_string}" if filter_string else "")
    filename = filename.replace("/", "-").replace("\\", "-")
    df_filtered.to_csv(f"{c.OUT_DIR}/{c.CSV_DIR}/{filename}.csv", index=False, encoding="utf-8")
    #save_figure(fig, filename)
    figures.append({
                    "filename": filename,
                    "fig": fig,
                    "title": title
                })
    return fig, filename

def grouped_histogram(df, 
                    bins=[2016, 2020, 2023, 2026],
                    type_filter=None,
                    param="count",
                    filename="documents",
                    collapse_all=True,
                    color_map=None,
                    pattern_map=None,
                    add_labels=False,
                    add_percentage=False,
                    label_map=None,
                    figures=[]):
    labels = [f"{s}-{e - 1}" for s, e in zip(bins[:-1], bins[1:])]
    label_string = ", ".join(labels)
    print(f"Plotting grouped histogram for {labels}...")
    df_filtered = df[(df["year"] >= bins[0]) & (df["year"] < bins[-1])].copy()
    df_filtered["year_range"] = pd.cut(
        df_filtered["year"], bins=bins, labels=labels, right=False
    )

    df_grouped = (
        df_filtered
        .groupby(["year_range", "type"], observed=True, as_index=False)["count"]
        .sum()
    )
    filter_string = ""
    type_name = ""
    if type_filter:
        if isinstance(type_filter, str):
            type_filter = [type_filter]
        for filter in type_filter:
            filter_string += filter + "_"
        df_grouped = df_grouped[df_grouped["type"].isin(type_filter)]
        if collapse_all:
            # relabel every selected type as the first one
            type_name = type_filter[0]
            for name in type_filter[1:]:
                type_name += " and " + name
            df_grouped["type"] = type_name
            if color_map:
                color_map[type_name] = color_map.get(type_filter[0])
            if pattern_map:
                pattern_map[type_name] = pattern_map.get(type_filter[0])

    if label_map:
        df_grouped["type"] = df_grouped["type"].map(label_map).fillna(df_grouped["type"])

    title=f"Documents by year, {label_string}" + (f" — {type_name}" if type_name else "")
    
    fig = px.bar(
            df_grouped,
            x=df_grouped["year_range"].astype(str),
            y="count",
            color="type",
            pattern_shape="type",
            color_discrete_map=color_map,
            pattern_shape_map=pattern_map,
            barmode="stack"
            )

    if add_percentage:
        totals_pct = df_grouped.groupby("year_range")[param].sum().reset_index()
        totals_pct = totals_pct.rename(columns={param: "total"})
        df_grouped = df_grouped.merge(totals_pct, on="year_range")
        df_grouped["percentage"] = (df_grouped[param] / df_grouped["total"] * 100).round(1)
        
        fig = px.bar(
            df_grouped,
            x=df_grouped["year_range"].astype(str),
            y=param,
            color_discrete_map=color_map,
            pattern_shape_map=pattern_map,
            color="type",
            pattern_shape="type",
            barmode="stack",
            text=df_grouped["percentage"].apply(lambda x: f"{x}%"),
        )
        fig.update_traces(textposition="inside", textfont=dict(color="white"))

    if add_labels:
        # calculate totals per year
        totals = df_grouped.groupby("year_range")["count"].sum().reset_index().sort_values("year_range")
        totals["type"] = "total"
        fig.add_scatter(
                x=totals["year_range"].astype(str),
                y=totals["count"],
                text=totals["count"],
                mode="text",
                textposition="top center",
                showlegend=False
            )

    fig.update_xaxes(title_text=None)
    fig.update_yaxes(title_text=None)

    unique_categories = df_grouped["type"].nunique()

    fig.update_layout(legend=dict(
                    orientation="h",
                    yanchor="top",
                    y=-.15,
                    xanchor="right",
                    x=1
                ),
                showlegend=True if unique_categories > 1 else False
    )

    for label in labels:
        filename += "_" + label
    filename += (f"_{filter_string}" if filter_string else "")
    filename = filename.replace("/", "-").replace("\\", "-")
    df_grouped.to_csv(f"{c.OUT_DIR}/{c.CSV_DIR}/{filename}.csv", index=False, encoding="utf-8")
    #save_figure(fig, filename)
    figures.append({
                        "filename": filename,
                        "fig": fig,
                        "title": title
                    })
    return fig, filename


def funding_treemap(df, param, 
                    min_year="", 
                    max_year="", 
                    threshold=1, 
                    color_scheme=None, 
                    pattern_scheme=None, 
                    figures=[]):
    print(f"Plotting funding treemap for {param}, {min_year}-{max_year}...")
    df[param] = df[param].fillna("Nessuno")
    df[param] = df.apply(
        lambda r: r[param] if r["count"] > threshold else "Altro", axis=1
    )
    df.loc[df["projectacronym"].isin(["Altro", "Nessuno"]), "fundingprogramme"] = None
    # merge all Other rows into one
    df_grouped = df.fillna("").groupby([param, "fundingprogramme"])["count"].sum().reset_index()
    title=f"Funding information ({param}), {min_year}-{max_year} (threshold = {threshold})"
    fig = px.treemap(
        df_grouped,
        path=[param],
        values="count",
        color=param,
        color_discrete_map=color_scheme
    )
    fig = apply_global_patterns(fig, pattern_scheme, df_grouped, param, "fundingprogramme", add_value=True)
    filename = f"{param}_{min_year}-{max_year}"
    df_grouped.to_csv(f"{c.OUT_DIR}/{c.CSV_DIR}/{filename}.csv", index=False, encoding="utf-8")
    #save_figure(fig, filename)
    figures.append({
                    "filename": filename,
                    "fig": fig,
                    "title": title
                })
    return fig, filename

def structures(df, param, 
               min_year="", 
               max_year="", 
               threshold=1, 
               df_map=None, 
               color_scheme=None, 
               pattern_scheme=None,
               figures=[]):
    print(f"Plotting treemap for {param}, {min_year}-{max_year}...")
    df_filtered = df[(df["year"] >= min_year) & (df["year"] <= max_year)]
    df_filtered = df_filtered.copy()
    df_filtered[param] = df_filtered.apply(
        lambda r: r[param] if r["count"] > threshold else "Altro", axis=1
    )
    # merge all Other rows into one
    df_grouped = df_filtered.groupby(param, dropna=False)["count"].sum().reset_index()
    df_grouped["structure"] = df_grouped["structure"].fillna("Altro")
    df_grouped = df_grouped[df_grouped[param] != ""]
    if df_map is not None:
        df_grouped = (df_grouped.merge(df_map, left_on="structure", right_on="subjectid", how="left")
                      .drop(columns=["subjectid", "structure"])
                      .rename(columns={"name": param}))
        df_grouped["structure"] = df_grouped["structure"].str.split(" - ").str[-1]
    df_grouped[param] = df_grouped[param].fillna("None")

    title=f"Structures, {min_year}-{max_year} (threshold = {threshold})"

    fig = px.treemap(
        df_grouped,
        path=[param],
        values="count",
        color=param,
        color_discrete_map=color_scheme
    )
    fig = apply_global_patterns(fig, pattern_scheme, add_value=True)
    filename = f"{param}_{min_year}-{max_year}"
    df_grouped.to_csv(f"{c.OUT_DIR}/{c.CSV_DIR}/{filename}.csv", index=False, encoding="utf-8")
    #save_figure(fig, filename)
    figures.append({
                    "filename": filename,
                    "fig": fig,
                    "title": title
                })
    return fig, filename

def creators(df, min_year="", max_year="", top_n=100, figures=[]):
    print(f"Plotting top {top_n} creators chart for {min_year}-{max_year}...")
    # combine family and given into one label
    df["creator"] = df["given"] + " " + df["family"]

    df_grouped = df.groupby("creator")["count"].sum().reset_index()
    df_grouped = df_grouped.nlargest(top_n, "count")

    title=f"Top {top_n} creators, {min_year}-{max_year}"

    fig = px.treemap(
        df_grouped,
        path=["creator"],
        values="count",
    )

    filename = f"top_{top_n}_creators_{min_year}-{max_year}"
    df_grouped.to_csv(f"{c.OUT_DIR}/{c.CSV_DIR}/{filename}.csv", index=False, encoding="utf-8")
    #save_figure(fig, filename)
    figures.append({
                    "filename": filename,
                    "fig": fig,
                    "title": title
                })
    return fig, filename

def apply_global_patterns(fig, pattern_scheme, df_source=None, param_col=None, custom_data_col=None, add_value=False):
    """
    Guarantees pattern mapping remains consistent across completely different plots,
    matching categories by name rather than position. Handles custom data mapping safely
    for treemaps if source data is provided.
    """
    # 1. Handle customdata mapping ONLY if all source dataframe arguments are passed
    if df_source is not None and param_col is not None and custom_data_col is not None:
        custom_map = dict(zip(df_source[param_col].astype(str), df_source[custom_data_col].astype(str)))
        ids = fig.data[0].ids
        
        aligned_customdata = []
        for sector_id in ids:
            if sector_id == "root" or not sector_id:
                aligned_customdata.append("")
            else:
                category_name = sector_id.split("/")[-1]
                aligned_customdata.append(custom_map.get(category_name, ""))
        
        # Inject customdata array safely into the primary trace
        fig.data[0].customdata = aligned_customdata
        
        # Apply the specific text template that utilizes the new customdata
        text_template = (
            "<span style='color: black; text-shadow: -2px -2px 0 #FFF, 2px -2px 0 #FFF, "
            "-2px 2px 0 #FFF, 2px 2px 0 #FFF, -2px 0 0 #FFF, 2px 0 0 #FFF, 0 -2px 0 #FFF, "
            "0 2px 0 #FFF;'>%{label} (%{value})<br>%{customdata}</span>"
        )
    elif add_value:
        text_template = (
            "<span style='color: black; text-shadow: -2px -2px 0 #FFF, 2px -2px 0 #FFF, "
            "-2px 2px 0 #FFF, 2px 2px 0 #FFF, -2px 0 0 #FFF, 2px 0 0 #FFF, 0 -2px 0 #FFF, "
            "0 2px 0 #FFF;'>%{label} (%{value})</span>"
        )
    else:
        text_template = (
            "<span style='color: black; text-shadow: -2px -2px 0 #FFF, 2px -2px 0 #FFF, "
            "-2px 2px 0 #FFF, 2px 2px 0 #FFF, -2px 0 0 #FFF, 2px 0 0 #FFF, 0 -2px 0 #FFF, "
            "0 2px 0 #FFF;'>%{label}</span>"
        )

    # 2. Extract Plotly's structural IDs for pattern matching (Shared logic)
    ids = fig.data[0].ids
    patterns_list = []
    for sector_id in ids:
        if sector_id == "root" or not sector_id:
            patterns_list.append("")  # Background root gets no pattern
        else:
            category_name = sector_id.split("/")[-1]
            patterns_list.append(pattern_scheme.get(category_name, ""))
            
    # 3. Apply styles universally to the figure trace
    fig.update_traces(
        texttemplate=text_template,

        marker=dict(
            pattern=dict(
                shape=patterns_list,
                solidity=0.1,         # Subtle opacity so it doesn't overpower the colors
                fgcolor="black",       # Forces pattern lines to be black
                fillmode="overlay"     # Preserves the solid background color map
            )
        )
    )
    return fig