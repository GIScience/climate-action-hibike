from unittest.mock import patch

import geopandas as gpd
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pytest
from climatoology.base.artifact import Artifact
from climatoology.base.exception import ClimatoologyUserError
from shapely import LineString

from bikeability.components.path_sharing.path_sharing import PathSharing
from bikeability.components.slope.slope_analysis import compute_slope, compute_slope_analysis, summarise_slope
from bikeability.components.utils.utils import IndicatorError


@pytest.fixture
def test_slope_paths():
    return gpd.GeoDataFrame(
        data={
            'osm_id': ['1', '2', '3'],
            'osm_type': ['way', 'way', 'way'],
            'path_sharing': [PathSharing.SHARED_WITH_PEDESTRIANS] * 3,
        },
        geometry=[
            LineString([(-100, 0.0), (0.0, 0.0), (0.0, 200)]),  # way/1 length = 100 + 200
            LineString([(80, 80), (130, 130)]),  # way/2 length = 50 * sqrt(2)
            LineString([(50, 50), (50, 0.0), (200, 0.0), (200, 100)]),  # way/3 length = 50 + 150 + 100
        ],
        crs='EPSG:32632',
    ).to_crs('EPSG:4326')


@pytest.fixture
def elevation_mock():
    """Three paths where
    - path 1 has a sharp change in first and second segments
    - path 2 has a constant slope
    - path 3 has a constant slope with a small change in the last segment (small enough to be merged)
    """

    def elevation_of(s3settings, points: pd.DataFrame) -> pd.Series:
        elevation_path1 = [5, -2] + np.arange(3, 8, step=1).tolist()  # path 1 has 7 points
        elevation_path2 = [0.1, 0.2, 0.3]  # path 2 has 3 points
        elevation_path3 = np.arange(1, 6, step=1).tolist() + [6 - 1 / 10, 7 + 0.5 / 10]  # path 3 has 7 points
        elevation = elevation_path1 + elevation_path2 + elevation_path3
        return pd.Series(elevation, index=points.index)

    with patch('mobility_tools.slope.slope.get_point_elevations', side_effect=elevation_of) as elevations:
        yield elevations


def test_compute_slope_analysis_with_exact_values(
    test_slope_paths, elevation_mock, default_s3_settings, compute_resources
):
    artifacts = compute_slope_analysis(
        paths=test_slope_paths, s3_settings=default_s3_settings, resources=compute_resources, segment_length=60
    )

    slopes = gpd.read_file(compute_resources.computation_dir / artifacts[0].filename)
    slopes['path_length'] = slopes.to_crs('EPSG:32632').length
    expected_slopes = pd.DataFrame(
        data={
            '@osmId': ['way_2', 'way_3'] + ['way_1'] * 6,
            'slope': [0.283, 2] + [14, 10] + [2.0] * 4,
            'path_length': [70.71, 300] + [50] * 6,
        }
    )
    pd.testing.assert_frame_equal(
        slopes[['@osmId', 'slope', 'path_length']], expected_slopes, check_dtype=False, check_like=True, atol=1e-1
    )

    for artifact in artifacts:
        assert isinstance(artifact, Artifact)


def test_compute_slope_fail_without_s3settings(default_paths, compute_resources):
    received = compute_slope(paths=default_paths, resources=compute_resources, s3_settings=None)
    assert isinstance(received, IndicatorError)


def test_compute_slope_analysis_fail_without_s3settings(default_paths, compute_resources):
    with pytest.raises(ClimatoologyUserError):
        compute_slope_analysis(paths=default_paths, resources=compute_resources, s3_settings=None)


def test_summarise_slope(default_slopes_gdf):
    histogram_chart = summarise_slope(path_slopes_data=default_slopes_gdf)

    assert isinstance(histogram_chart, go.Figure)
    np.testing.assert_array_equal(histogram_chart.data[0].x, [1, 2, 3, 6.9])
