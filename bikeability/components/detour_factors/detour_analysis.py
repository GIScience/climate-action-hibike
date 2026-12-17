import logging
from importlib.resources import read_text
from typing import Self, override

import geopandas as gpd
import matplotlib.colors as mcolors
import matplotlib.pyplot as pyplt
import numpy as np
import plotly.graph_objects as go
import shapely
from climatoology.base.artifact import Artifact, ArtifactMetadata
from climatoology.base.artifact_creators import create_plotly_chart_artifact, create_vector_artifact
from climatoology.base.computation import ComputationResources
from climatoology.base.exception import ClimatoologyUserError
from mobility_tools.detour_factors import get_detour_factors
from mobility_tools.settings import ORSSettings
from mobility_tools.utils.exceptions import SizeLimitExceededError
from plotly.graph_objects import Figure
from pydantic_extra_types.color import Color

from bikeability.components.utils.colors import ColorCategories
from bikeability.components.utils.utils import IndicatorError, Topics

log = logging.getLogger(__name__)


def compute_detour_factors(
    aoi: shapely.MultiPolygon,
    paths: gpd.GeoDataFrame,
    resources: ComputationResources,
    ors_settings: ORSSettings | None,
) -> list[Artifact] | IndicatorError:
    try:
        detour_artifacts = detour_factor_analysis(aoi, paths, ors_settings=ors_settings, resources=resources)
        return detour_artifacts
    except Exception as e:
        return IndicatorError(e, indicator_name='Detour Factors')


def detour_factor_analysis(
    aoi: shapely.MultiPolygon,
    paths: gpd.GeoDataFrame,
    ors_settings: ORSSettings | None,
    resources: ComputationResources,
) -> list[Artifact]:
    if ors_settings is None:
        raise ClimatoologyUserError('Could not run detour factors, as plugin was initialised without ORS settings')

    try:
        detour_factors = get_detour_factors(
            aoi=aoi, paths=paths, ors_settings=ors_settings, profile='cycling-regular', resolution=9
        )
    except SizeLimitExceededError:
        raise ClimatoologyUserError('Detour Factors failed on an aoi too large for computation timeout.')

    detour_artifact = build_detour_factor_artifact(detour_factor_data=detour_factors, resources=resources)

    summary = summarise_detour(detour_factors)
    summary_artifact = build_detour_summary_artifact(summary, resources)
    return [detour_artifact, summary_artifact]


def build_detour_factor_artifact(detour_factor_data: gpd.GeoDataFrame, resources: ComputationResources) -> Artifact:
    """Artifact containing a GeoJSON with hex-grid cells and the Detour Factor."""

    detour_data = apply_color_and_label(detour_factor_data)

    metadata = ArtifactMetadata(
        name='Detour Factor',
        primary=True,
        tags={Topics.CONNECTIVITY, Topics.BARRIERS},
        filename='hexgrid_detours',
        summary='Can I reach my surroundings without big detours?',
        description=read_text('bikeability.resources.info.detour_factors', 'description.md'),
    )

    return create_vector_artifact(
        data=detour_data[['detour_factor', 'color', 'label', 'geometry']],
        metadata=metadata,
        resources=resources,
    )


class DetourCategory(ColorCategories):
    LOW_DETOUR = 0.0
    MEDIUM_DETOUR = 2.0
    HIGH_DETOUR = 3.0
    UNREACHABLE = np.nan

    @classmethod
    def get_visible(cls) -> list[Self]:
        return [cls.MEDIUM_DETOUR, cls.HIGH_DETOUR, cls.UNREACHABLE]

    @classmethod
    @override
    def get_qualitative_colors(cls) -> dict[Self, Color]:
        return DETOUR_FACTOR_COLOR_MAP


def apply_color_and_label(detour_factor_data: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    def categorize_detour(detour_value):
        if detour_value < DetourCategory.MEDIUM_DETOUR.value:
            return DetourCategory.LOW_DETOUR
        elif detour_value < DetourCategory.HIGH_DETOUR.value:
            return DetourCategory.MEDIUM_DETOUR
        elif detour_value >= DetourCategory.HIGH_DETOUR.value:
            return DetourCategory.HIGH_DETOUR
        else:
            return DetourCategory.UNREACHABLE

    detour_factor_data['detour_category'] = detour_factor_data['detour_factor'].apply(categorize_detour)
    detour_factor_data_no_low = detour_factor_data.loc[
        detour_factor_data['detour_category'] != DetourCategory.LOW_DETOUR
    ].copy(deep=False)

    detour_factor_data_no_low['color'] = detour_factor_data_no_low['detour_category'].map(
        DetourCategory.get_qualitative_colors()
    )

    detour_factor_data_no_low['label'] = detour_factor_data_no_low.detour_category.apply(apply_labels)

    return detour_factor_data_no_low


def apply_labels(detour_category: DetourCategory) -> str:
    match detour_category:
        case DetourCategory.MEDIUM_DETOUR:
            return 'Medium Detour'
        case DetourCategory.HIGH_DETOUR:
            return 'High Detour'
        case DetourCategory.UNREACHABLE:
            return 'Unreachable'


def summarise_detour(
    hexgrid: gpd.GeoDataFrame,
) -> Figure:
    log.info('Summarising detour factor stats')
    stats = hexgrid.dropna(how='any')

    min_value = stats['detour_factor'].min()
    max_value = stats.loc[stats['detour_factor'] != np.inf, 'detour_factor'].max()
    counts, bin_edges = np.histogram(stats['detour_factor'], bins=30, range=(min_value, max_value))

    cmap = pyplt.get_cmap('YlOrRd', len(counts))
    colors = [mcolors.to_hex(cmap(i)) for i in range(len(counts))]

    histogram = go.Histogram(
        x=stats['detour_factor'],
        nbinsx=30,
        histnorm='percent',
        marker=dict(color=colors),
        hovertemplate='Range: %{x}<br>Percentage: %{y:.2f}%<extra></extra>',
    )

    detour_fig = go.Figure(data=[histogram])

    detour_fig.update_layout(
        title=dict(
            subtitle=dict(text='Percentage', font=dict(size=14)),
        ),
        xaxis_title='Detour Factor',
        yaxis_title=None,
        margin=dict(t=30, b=60, l=80, r=30),
    )
    return detour_fig


def build_detour_summary_artifact(aoi_aggregate: Figure, resources: ComputationResources) -> Artifact:
    number_inf_detour_cells = sum(np.isinf(aoi_aggregate['data'][0]['x']))

    metadata = ArtifactMetadata(
        name='Histogram of Detour Factors',
        primary=True,
        tags={Topics.CONNECTIVITY, Topics.BARRIERS, Topics.SUMMARY},
        filename='aggregation_aoi_detour',
        summary='How are detour factor values distributed?',
        description=f'The area contains {number_inf_detour_cells} (partly) unreachable hexagon{"" if number_inf_detour_cells == 1 else "s"}.',
    )

    return create_plotly_chart_artifact(figure=aoi_aggregate, metadata=metadata, resources=resources)


DETOUR_FACTOR_COLOR_MAP = {
    DetourCategory.MEDIUM_DETOUR: Color('#eea321'),
    DetourCategory.HIGH_DETOUR: Color('#e75a13'),
    DetourCategory.UNREACHABLE: Color('#990404'),
}
