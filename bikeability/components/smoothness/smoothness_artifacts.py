from importlib.resources import read_text

import geopandas as gpd
from climatoology.base.artifact import Artifact, ArtifactMetadata
from climatoology.base.artifact_creators import create_vector_artifact
from climatoology.base.computation import ComputationResources

from bikeability.components.smoothness.smoothness import SmoothnessCategory, get_smoothness
from bikeability.components.utils.utils import IndicatorError, Topics


def compute_smoothness(paths: gpd.GeoDataFrame, resources: ComputationResources) -> list[Artifact] | IndicatorError:
    try:
        smoothness_paths = get_smoothness(paths)
        return [build_smoothness_artifact(smoothness_paths, resources)]
    except Exception as e:
        return IndicatorError(e, indicator_name='Smoothness')


def build_smoothness_artifact(
    smoothness_paths: gpd.GeoDataFrame,
    resources: ComputationResources,
    cmap_name: str = 'coolwarm',
) -> Artifact:
    smoothness_paths['label'] = smoothness_paths.smoothness.apply(lambda r: r.value)
    smoothness_paths['color'] = smoothness_paths.label.map(
        SmoothnessCategory.get_qualitative_colors(colormap=cmap_name)
    )
    metadata = ArtifactMetadata(
        name='Path Smoothness',
        summary=read_text('bikeability.resources.info.path_smoothness', 'summary.md'),
        description=read_text('bikeability.resources.info.path_smoothness', 'description.md'),
        tags={Topics.SURFACE},
        filename='smoothness',
    )

    return create_vector_artifact(
        data=smoothness_paths[['osm_id', 'osm_type', 'color', 'label', 'geometry']],
        resources=resources,
        metadata=metadata,
    )
