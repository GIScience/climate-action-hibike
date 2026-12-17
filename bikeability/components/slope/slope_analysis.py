import logging
from importlib.resources import read_text

import geopandas as gpd
import matplotlib.colors as mcolors
import matplotlib.pyplot as pyplt
import numpy as np
import plotly.graph_objects as go
from climatoology.base.artifact import Artifact, ArtifactMetadata, ContinuousLegendData, Legend
from climatoology.base.artifact_creators import create_plotly_chart_artifact, create_vector_artifact
from climatoology.base.computation import ComputationResources
from climatoology.base.exception import ClimatoologyUserError
from mobility_tools.settings import S3Settings
from mobility_tools.slope import get_paths_slopes, merge_similar_slopes
from plotly.graph_objs import Figure

from bikeability.components.path_sharing.path_sharing import PathSharing
from bikeability.components.utils.colors import get_continuous_colors
from bikeability.components.utils.utils import IndicatorError, Topics

log = logging.getLogger(__name__)


def compute_slope(
    resources: ComputationResources, paths: gpd.GeoDataFrame, s3_settings: S3Settings | None
) -> list[Artifact] | IndicatorError:
    try:
        slope_artifacts = compute_slope_analysis(paths, s3_settings, resources)
        return slope_artifacts
    except Exception as e:
        return IndicatorError(e, indicator_name='Slope')


def compute_slope_analysis(
    paths: gpd.GeoDataFrame, s3_settings: S3Settings | None, resources: ComputationResources, segment_length: float = 30
) -> list[Artifact]:
    if s3_settings is None:
        raise ClimatoologyUserError('Plugin was initialised without S3 settings')
    log.info('Computing slopes for paths')

    paths['@osmId'] = paths['osm_type'] + '_' + paths['osm_id']
    paths.drop(columns=['osm_type', 'osm_id'], inplace=True)

    multi_line_paths = paths[paths.geom_type.isin(['LineString', 'MultiLineString'])]
    multi_line_paths = multi_line_paths.loc[multi_line_paths.path_sharing.isin(PathSharing.get_bikeable())].copy(
        deep=False
    )
    line_string_paths = multi_line_paths.set_index('@osmId').explode(ignore_index=False)
    line_string_paths = line_string_paths[line_string_paths.geom_type.str.contains('LineString')].reset_index()

    if line_string_paths.empty:
        raise ClimatoologyUserError('No linear paths to calculate slope for.')

    # Calculate the slope for each path segment.
    paths_with_slopes = get_paths_slopes(line_string_paths, s3_settings, segment_length=segment_length, id_col='@osmId')
    paths_with_slopes['slope'] = paths_with_slopes['slope'].abs()

    smoothed_slopes = merge_similar_slopes(paths_with_slopes, id_col='@osmId')

    slope_artifact = build_slope_artifact(path_slopes_data=smoothed_slopes, resources=resources)
    log.info('Slope computed')
    slope_summary = summarise_slope(paths_with_slopes)
    slope_summary_artifact = build_slope_summary_artifact(slope_summary, resources)

    return [slope_artifact, slope_summary_artifact]


def build_slope_artifact(
    path_slopes_data: gpd.GeoDataFrame,
    resources: ComputationResources,
    cmap_name: str = 'coolwarm',
) -> Artifact:
    log.debug('Building slope artifact')
    legend_lower_bound, legend_upper_bound = 0, 6
    path_slopes_data['color'] = get_continuous_colors(
        path_slopes_data['slope'],
        cmap_name,
        vmin=legend_lower_bound,
        vmax=legend_upper_bound,
    )

    # Clean data for labels
    path_slopes_data['label'] = path_slopes_data['slope'].apply(lambda slope: f'{slope:.2f}%')

    legend = Legend(
        legend_data=ContinuousLegendData(
            cmap_name=cmap_name,
            ticks={
                f'Flat {legend_lower_bound}%': 0.0,
                'Very Gentle (1.5%)': 0.25,
                'Moderate (3%)': 0.5,
                'Considerable (4.5%)': 0.75,
                f'Steep (> {legend_upper_bound}%)': 1.0,
            },
        )
    )

    metadata = ArtifactMetadata(
        name='Slope',
        primary=True,
        tags={Topics.BARRIERS},
        filename='slope',
        summary='How steep is my path?',
        description=read_text('bikeability.resources.info.slope', 'description.md'),
    )

    return create_vector_artifact(
        data=path_slopes_data,
        metadata=metadata,
        resources=resources,
        legend=legend,
    )


def summarise_slope(
    path_slopes_data: gpd.GeoDataFrame,
    cmap_name: str = 'coolwarm',
) -> Figure:
    log.info('Summarising slope stats')
    stats = path_slopes_data.dropna(how='any')

    lower_bound, upper_bound = 0, 7  # 6%+1
    clipped = stats['slope'].clip(lower=lower_bound, upper=upper_bound - 0.1)

    bins = upper_bound
    pre_bin_edges = np.linspace(lower_bound, bins, bins + 1)
    counts, bin_edges = np.histogram(clipped, bins=pre_bin_edges)
    assert np.abs(pre_bin_edges - bin_edges).sum() < 1e-2, f'Expected bin edges {pre_bin_edges} to match {bin_edges}'

    cmap = pyplt.get_cmap(cmap_name, len(counts))
    colors = [mcolors.to_hex(cmap(i)) for i in range(len(counts))]

    histogram = go.Histogram(
        x=clipped,
        nbinsx=bins,
        histnorm='percent',
        marker=dict(color=colors),
        hovertemplate='Range: %{x}<br>Percentage: %{y:.2f}%<extra></extra>',
        xbins=dict(start=lower_bound, end=upper_bound, size=(upper_bound - lower_bound) / bins),
    )

    slope_fig = go.Figure(data=[histogram])

    # Replace the last tick label with '>100'
    tick_vals = list(bin_edges[::3])  # every 3rd edge to avoid crowding
    tick_text = [str(round(v)) for v in tick_vals]
    tick_text[-1] = f'≥{tick_text[-1]}'  # if int(tick_text[-1]) < upper_bound else '≥6'

    slope_fig.update_layout(
        title=dict(
            subtitle=dict(text='Frequency', font=dict(size=14)),
        ),
        xaxis=dict(
            title='Slope [%]',
            range=[lower_bound, upper_bound],
            tickvals=tick_vals,
            ticktext=tick_text,
        ),
        yaxis_title=None,
        margin=dict(t=30, b=60, l=80, r=30),
    )

    return slope_fig


def build_slope_summary_artifact(aoi_aggregate: Figure, resources: ComputationResources) -> Artifact:
    metadata = ArtifactMetadata(
        name='Histogram of Slope Values',
        primary=True,
        tags={Topics.BARRIERS, Topics.SUMMARY},
        filename='aggregation_aoi_slope',
        summary='How are slope values distributed?',
    )

    return create_plotly_chart_artifact(figure=aoi_aggregate, metadata=metadata, resources=resources)
