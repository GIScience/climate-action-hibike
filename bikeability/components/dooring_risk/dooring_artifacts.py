from importlib.resources import read_text

import geopandas as gpd
import plotly.graph_objects as go
import shapely
from climatoology.base.artifact import Artifact, ArtifactMetadata, Legend
from climatoology.base.artifact_creators import create_plotly_chart_artifact, create_vector_artifact
from climatoology.base.computation import ComputationResources
from ohsome_py2.client import OhsomeClient

from bikeability.components.dooring_risk.dooring_risk import DooringRiskCategory, get_dooring_risk, get_parallel_parking
from bikeability.components.dooring_risk.dooring_risk_summary import summarise_dooring_risk
from bikeability.components.utils.utils import IndicatorError, Topics, get_buffered_aoi, get_utm_zone


def compute_dooring_risk(
    aoi: shapely.MultiPolygon, paths: gpd.GeoDataFrame, resources: ComputationResources, ohsome: OhsomeClient
) -> list[Artifact] | IndicatorError:
    try:
        buffered_aoi = get_buffered_aoi(aoi)
        parallel_car_parking = get_parallel_parking(aoi=buffered_aoi, ohsome=ohsome)
        dooring_risk_paths = get_dooring_risk(paths, parallel_car_parking)
        dooring_risk_stacked_bar = summarise_dooring_risk(dooring_risk_paths, get_utm_zone(aoi))
        dooring_risk_artifact = build_dooring_artifact(dooring_risk_paths, resources)
        dooring_risk_stacked_bar_artifact = build_dooring_risk_stacked_bar_artifact(dooring_risk_stacked_bar, resources)
        return [dooring_risk_artifact, dooring_risk_stacked_bar_artifact]
    except Exception as e:
        return IndicatorError(e, indicator_name='Dooring Risk')


def build_dooring_artifact(
    dooring_risk_paths: gpd.GeoDataFrame,
    resources: ComputationResources,
) -> Artifact:
    legend = Legend(
        legend_data=DooringRiskCategory.get_qualitative_colors(),
    )

    dooring_risk_paths['color'] = dooring_risk_paths.dooring_category.apply(
        lambda category: DooringRiskCategory.get_qualitative_colors().get(category.value)
    )

    metadata = ArtifactMetadata(
        name='Dooring Risk',
        primary=True,
        tags={Topics.TRAFFIC, Topics.SAFETY},
        filename='cycling_infrastructure_dooring_risk',
        summary=read_text('bikeability.resources.info.dooring_risk', 'summary.md'),
        description=read_text('bikeability.resources.info.dooring_risk', 'description.md'),
    )

    dooring_risk_paths['label'] = dooring_risk_paths['dooring_category'].apply(lambda x: x.value)

    return create_vector_artifact(
        data=dooring_risk_paths[['osm_id', 'osm_type', 'color', 'label', 'geometry']],
        metadata=metadata,
        resources=resources,
        legend=legend,
    )


def build_dooring_risk_stacked_bar_artifact(aoi_aggregate: go.Figure, resources: ComputationResources) -> Artifact:
    metadata = ArtifactMetadata(
        name='Distribution of Dooring Risk',
        summary='How is the total length of paths distributed across the dooring risk categories?',
        tags={Topics.TRAFFIC, Topics.SAFETY, Topics.SUMMARY},
    )

    return create_plotly_chart_artifact(
        figure=aoi_aggregate,
        metadata=metadata,
        resources=resources,
    )
