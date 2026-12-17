import geopandas as gpd
import geopandas.testing as gpdtest
import pandas as pd
import pytest
import shapely
from climatoology.base.exception import ClimatoologyUserError
from climatoology.utility.naturalness import NaturalnessIndex
from plotly.graph_objects import Figure
from pyproj import CRS

from bikeability.components.naturalness import (
    _preprocess_path_lines,
    compute_naturalness,
    get_naturalness,
    summarise_naturalness,
)
from bikeability.components.utils.utils import IndicatorError


@pytest.fixture
def naturalness_test_lines() -> gpd.GeoDataFrame:
    path_lines = gpd.GeoDataFrame(
        index=[1, 2, 3],
        data={'osm_id': ['a', 'b', 'c'], 'osm_type': ['way', 'way', 'way'], 'osm_tags': [{'tunnel': 'yes'}, {}, {}]},
        geometry=[
            shapely.LineString([[12.4, 48.25], [12.4, 48.30]]),  # width = 0
            shapely.LineString([[12.41, 48.25], [12.41, 48.30]]),  # width = 0
            shapely.LineString([[12.4, 48.25], [12.45, 48.25]]),  # height = 0
        ],
        crs='EPSG:4326',
    )

    return path_lines


@pytest.fixture
def naturalness_test_polygons() -> gpd.GeoDataFrame:
    polygon_geom = shapely.Polygon(((12.3, 48.2), (12.3, 48.25), (12.35, 48.25), (12.3, 48.25)))
    polygons = gpd.GeoDataFrame(
        index=[3, 4],
        data={'osm_id': ['d', 'd'], 'osm_type': ['relation', 'relation'], 'osm_tags': [{}]},
        geometry=[polygon_geom, polygon_geom],
        crs='EPSG:4326',
    )

    return polygons


def test_preprocess_line_paths(naturalness_test_lines, naturalness_test_polygons):
    expected_valid_path_lines = gpd.GeoDataFrame(
        index=[1, 2, 3],
        data={'osm_id': ['a', 'b', 'c'], 'osm_type': ['way', 'way', 'way']},
        geometry=[
            shapely.LineString([[12.4, 48.25], [12.4 + 0.000009, 48.30]]),  # width = 0
            shapely.LineString([[12.41, 48.25], [12.41 + 0.000009, 48.30]]),  # width = 0
            shapely.LineString([[12.4, 48.25], [12.45, 48.25 + 0.000009]]),  # height = 0
        ],
        crs='EPSG:4326',
    )

    computed_valid_path_lines = _preprocess_path_lines(naturalness_test_lines)
    computed_valid_path_lines.drop(columns=['osm_tags'], inplace=True)

    gpdtest.assert_geodataframe_equal(computed_valid_path_lines, expected_valid_path_lines, check_like=True)


def test_get_naturalness(naturalness_utility_mock, naturalness_test_lines, naturalness_test_polygons):
    paths: gpd.GeoDataFrame = pd.concat([naturalness_test_lines, naturalness_test_polygons])

    computed_naturalness = get_naturalness(
        paths=paths,
        nature_utility=naturalness_utility_mock,
        nature_index=NaturalnessIndex.NDVI,
    )

    expected_naturalness = gpd.GeoDataFrame(
        index=[0, 1, 2],
        geometry=[
            shapely.LineString([[12.4, 48.25], [12.4, 48.30]]),
            shapely.LineString([[12.41, 48.25], [12.41, 48.30]]),
            shapely.Polygon([[12.4, 48.25], [12.4, 48.30], [12.41, 48.30]]),
        ],
        data={
            'osm_id': ['a', 'b', 'd'],
            'osm_type': ['way', 'way', 'relation'],
            'naturalness': [0.0, 0.6, 0.6],
        },  # Walkability: 0.5, 0.6
        crs=CRS.from_epsg(4326),
    )

    gpdtest.assert_geodataframe_equal(computed_naturalness, expected_naturalness, check_like=True)


def test_compute_naturalness_without_naturalness_utility(naturalness_test_lines, default_aoi, compute_resources):
    received = compute_naturalness(
        aoi=default_aoi, resources=compute_resources, paths=naturalness_test_lines, naturalness_utility=None
    )
    assert isinstance(received, IndicatorError)


def test_get_naturalness_without_naturalness_utility(naturalness_test_lines):
    with pytest.raises(ClimatoologyUserError):
        get_naturalness(paths=naturalness_test_lines, nature_index=NaturalnessIndex.NDVI, nature_utility=None)


def test_get_naturalness_missing_geometry_types(
    naturalness_utility_mock, naturalness_test_lines, naturalness_test_polygons
):
    result_no_polygons = get_naturalness(
        naturalness_test_lines, nature_utility=naturalness_utility_mock, nature_index=NaturalnessIndex.NDVI
    )
    result_no_lines = get_naturalness(
        naturalness_test_polygons, nature_utility=naturalness_utility_mock, nature_index=NaturalnessIndex.NDVI
    )

    result = pd.concat([result_no_polygons, result_no_lines], ignore_index=True)

    expected_naturalness = gpd.GeoDataFrame(
        geometry=[
            shapely.LineString([[12.4, 48.25], [12.4, 48.30]]),
            shapely.LineString([[12.41, 48.25], [12.41, 48.30]]),
            shapely.Polygon([[12.4, 48.25], [12.4, 48.30], [12.41, 48.30]]),
        ],
        data={
            'naturalness': [0.0, 0.6, 0.6],
            'osm_id': ['a', 'b', 'd'],
            'osm_type': ['way', 'way', 'relation'],
        },  # Walkability: 0.5, 0.6
        crs=CRS.from_epsg(4326),
    )

    gpdtest.assert_geodataframe_equal(result, expected_naturalness, check_like=True)


def test_summarise_naturalness(default_path_geometry, default_polygon_geometry):
    input_paths = gpd.GeoDataFrame(
        data={
            'naturalness': [0.4, 0.6],
            'geometry': [default_path_geometry] + [default_polygon_geometry],
        },
        crs='EPSG:4326',
    )
    bar_chart = summarise_naturalness(paths=input_paths, projected_crs=CRS.from_user_input(32632))

    assert isinstance(bar_chart, Figure)
    assert bar_chart['data'][0]['x'] == ('Medium (0.3 to 0.6)',)
    assert bar_chart['data'][0]['y'] == (0.12,)
