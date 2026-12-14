import logging

import geopandas as gpd
import pandas as pd
import plotly.graph_objects as go
import shapely
from climatoology.base.artifact import Artifact, ArtifactMetadata
from climatoology.base.artifact_creators import create_plotly_chart_artifact
from climatoology.base.computation import ComputationResources
from pyproj import CRS

from bikeability.components.path_sharing.path_sharing import PathSharing
from bikeability.components.utils.utils import IndicatorError, Topics, calculate_length, get_utm_zone

log = logging.getLogger(__name__)


def compute_aoi_summary_category(
    paths: gpd.GeoDataFrame, aoi: shapely.MultiPolygon, resources: ComputationResources
) -> list[Artifact] | None:
    try:
        aoi_summary_category_stacked_bar = summarise_aoi(paths, get_utm_zone(aoi))
        return [build_aoi_summary_category_stacked_bar_artifact(aoi_summary_category_stacked_bar, resources)]
    except Exception as e:
        raise IndicatorError(e, indicator_name='AOI Summary')


def summarise_aoi(
    paths: gpd.GeoDataFrame,
    projected_crs: CRS,
    length_resolution_m: int = 1000,
) -> go.Figure:
    """
    Creates a stacked bar chart summarizing path sharing by length.
    """

    log.info('Summarising Bikeable Path Categories')

    line_paths = paths[
        paths.geom_type.isin(['LineString', 'MultiLineString'])
    ]  # summarizing only makes sense by length, if we include polygons we need a different metric
    stats = calculate_length(length_resolution_m, line_paths, projected_crs)

    summary = stats.groupby('path_sharing', dropna=False, sort=False, as_index=False)['length'].sum()
    category_order = PathSharing.get_visible()
    summary['path_sharing'] = pd.Categorical(summary['path_sharing'], categories=category_order, ordered=True)
    summary_sorted = summary.sort_values('path_sharing').dropna()

    total_length = summary_sorted['length'].sum()
    summary_sorted['percent'] = summary_sorted['length'] / total_length * 100

    summary_sorted['path_sharing'] = summary_sorted.path_sharing.apply(lambda cat: cat.value)
    stacked_bar_colors = summary_sorted.path_sharing.map(PathSharing.get_qualitative_colors(colormap='coolwarm'))
    stacked_bar_colors = [c.as_hex() for c in stacked_bar_colors]

    category_fig_stacked_bar = go.Figure()

    for i, row in summary_sorted.reset_index(drop=True).iterrows():
        category_fig_stacked_bar.add_trace(
            go.Bar(
                y=['Path Types'],
                x=[row['percent']],
                name=row['path_sharing'].replace('_', ' ').capitalize(),
                orientation='h',
                marker_color=stacked_bar_colors[i],
                hovertemplate=f'{row["path_sharing"]}: {row["length"]:.2f} km ({row["percent"]:.1f}%)<extra></extra>'.replace(
                    '_', ' '
                ).capitalize(),
                legendrank=len(summary_sorted) - i,
                showlegend=True,
            )
        )

    category_fig_stacked_bar.update_layout(
        barmode='stack',
        height=300,
        margin=dict(t=30, b=80, l=30, r=30),
        xaxis_title=f'Percentage of the {round(sum(summary_sorted["length"]), 2)} km of paths in each category',
        yaxis=dict(showticklabels=False),
        legend=dict(
            orientation='h',
            yanchor='top',
            y=-1,
            xanchor='center',
            x=0.5,
            font=dict(size=12),
        ),
    )

    return category_fig_stacked_bar


def build_aoi_summary_category_stacked_bar_artifact(
    aoi_aggregate: go.Figure, resources: ComputationResources
) -> Artifact:
    metadata = ArtifactMetadata(
        name='Distribution of Path Sharing',
        summary='How is the total length of paths distributed across the path sharing categories? '
        'Each category indicates with which other road users cyclists share the path.',
        tags={Topics.TRAFFIC, Topics.SUMMARY},
    )

    return create_plotly_chart_artifact(
        figure=aoi_aggregate,
        metadata=metadata,
        resources=resources,
    )
