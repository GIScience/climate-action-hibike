from importlib.resources import read_text

import geopandas as gpd
from climatoology.base.artifact import Artifact, ArtifactMetadata, Legend
from climatoology.base.artifact_creators import create_vector_artifact
from climatoology.base.computation import ComputationResources

from bikeability.components.path_sharing.path_sharing import PathSharing
from bikeability.components.utils.utils import IndicatorError, Topics


def compute_path_sharing(
    paths: gpd.GeoDataFrame,
    resources: ComputationResources,
    cmap_name: str = 'coolwarm',
) -> list[Artifact] | IndicatorError:
    try:
        return build_path_sharing_artifact(paths, resources, cmap_name)
    except Exception as e:
        return IndicatorError(e, indicator_name='Path Sharing')


def build_path_sharing_artifact(
    paths: gpd.GeoDataFrame, resources: ComputationResources, cmap_name: str = 'coolwarm'
) -> list[Artifact]:
    paths_without_restriction = paths[paths.path_sharing.isin(PathSharing.get_visible())].copy(deep=False)

    legend_data = PathSharing.get_qualitative_colors(colormap=cmap_name)
    paths_without_restriction['color'] = paths_without_restriction.path_sharing.apply(
        lambda category: legend_data.get(category.value)
    )

    paths_without_restriction['label'] = paths_without_restriction.path_sharing.apply(lambda r: r.value)

    metadata = ArtifactMetadata(
        name='Path Sharing',
        primary=True,
        tags={Topics.TRAFFIC},
        summary=read_text('bikeability.resources.info.path_sharing', 'summary.md'),
        description=read_text('bikeability.resources.info.path_sharing', 'description.md'),
    )

    artifact = create_vector_artifact(
        data=paths_without_restriction[['osm_id', 'osm_type', 'color', 'label', 'geometry']],
        metadata=metadata,
        resources=resources,
        legend=Legend(
            title='Who Shares This Path with Me?',
            legend_data=legend_data,
        ),
    )

    return [artifact]
