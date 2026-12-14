import logging
from typing import Dict, Self, override

import geopandas as gpd
import pandas as pd
import shapely
from ohsome_filter_to_sql.main import OhsomeFilter
from ohsome_py2.client import OhsomeClient
from pydantic_extra_types import Color

from bikeability.components.path_sharing.path_sharing import PathSharing
from bikeability.components.utils.colors import ColorCategories
from bikeability.components.utils.utils import fetch_osm_data

log = logging.getLogger(__name__)


class DooringRiskCategory(ColorCategories):
    DOORING_SAFE = 'no_dooring'
    DOORING_RISK = 'risk_of_dooring'
    UNKNOWN = 'unknown'

    @classmethod
    def get_hidden(cls) -> list[Self]:
        return list()

    @classmethod
    def get_visible(cls) -> list[Self]:
        return [category for category in cls if category not in cls.get_hidden()]

    @classmethod
    @override
    def get_qualitative_colors(cls) -> Dict[str, Color]:
        return {
            DooringRiskCategory.DOORING_SAFE.value: Color('#617CCC'),
            DooringRiskCategory.DOORING_RISK.value: Color('#FF675C'),
            DooringRiskCategory.UNKNOWN.value: Color('grey'),
        }


class DooringRiskFilters:
    def dooring_safe(self, d: Dict) -> bool:
        safe_orientations = ['diagonal', 'perpendicular']
        return (
            d.get('parking:both') == 'no'
            or (d.get('parking:both:orientation') in safe_orientations)
            or (
                d.get('parking:left:orientation') in safe_orientations
                and d.get('parking:right:orientation') in safe_orientations
            )
            or (d.get('parking:left') == 'no' and d.get('parking:right:orientation') in safe_orientations)
            or (d.get('parking:right') == 'no' and d.get('parking:left:orientation') in safe_orientations)
            or (
                d.get('parking:both:restriction') in ['no_parking', 'no_stopping']
                and not d.get('parking:both:restriction:conditional')
            )
            or (
                d.get('parking:left:restriction') in ['no_parking', 'no_stopping']
                and not d.get('parking:left:restriction:conditional')
            )
            # deprecated but still common way of tagging parking
            or (d.get('parking:lane:both') == 'no')
        )

    def dooring_risk(self, d: Dict) -> bool:
        parking_orientation_tags = [
            'parking:both:orientation',
            'parking:left:orientation',
            'parking:right:orientation',
            'parking:lane:both',
            'parking:lane:left',
            'parking:lane:right',
        ]
        parking_orientation = [d.get(tag) for tag in parking_orientation_tags]
        return 'parallel' in parking_orientation


def apply_dooring_filters(row: pd.Series) -> DooringRiskCategory:
    if row['path_sharing'] in [
        PathSharing.EXCLUSIVE,
        PathSharing.SHARED_WITH_PEDESTRIANS,
        PathSharing.REQUIRES_DISMOUNTING,
    ]:
        # Treat Paths that are not shared with motorised traffic as safe from dooring
        return DooringRiskCategory.DOORING_SAFE

    if row['parking']:
        # Paths with Separate Parking
        return DooringRiskCategory.DOORING_RISK

    filters = DooringRiskFilters()

    match row['osm_tags']:
        case x if filters.dooring_risk(x):
            return DooringRiskCategory.DOORING_RISK
        case x if filters.dooring_safe(x):
            return DooringRiskCategory.DOORING_SAFE
        case _:
            return DooringRiskCategory.UNKNOWN


def get_dooring_risk(paths: gpd.GeoDataFrame, parking: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    log.debug('Applying dooring risk rating')

    paths = paths[paths.path_sharing.isin(PathSharing.get_bikeable())]

    polygon_paths = paths[paths.geom_type.isin(['Polygon', 'MultiPolygon'])].copy(deep=False)
    polygon_paths['dooring_category'] = DooringRiskCategory.DOORING_SAFE

    line_paths = paths[paths.geom_type.isin(['LineString', 'MultiLineString'])]

    if line_paths.empty:
        return polygon_paths[['osm_id', 'osm_type', 'geometry', 'dooring_category']]

    line_paths_with_parking = find_nearest_parking(line_paths, parking)

    line_paths_with_parking['dooring_category'] = line_paths_with_parking.apply(apply_dooring_filters, axis=1)

    dooring_risk_paths = pd.concat([polygon_paths, line_paths_with_parking], ignore_index=True)

    return gpd.GeoDataFrame(dooring_risk_paths[['osm_id', 'osm_type', 'geometry', 'dooring_category']])


def get_parallel_parking(ohsome: OhsomeClient, aoi: shapely.MultiPolygon) -> gpd.GeoDataFrame:
    log.debug('Extracting parallel car parking')
    parking_paths = fetch_osm_data(aoi, parallel_parking_filter('line'), ohsome)
    parking_polygons = fetch_osm_data(aoi, parallel_parking_filter('polygon'), ohsome)

    return pd.concat([parking_paths, parking_polygons])  # type: ignore


def find_nearest_parking(line_paths, parking):
    utm_crs = line_paths.estimate_utm_crs()
    line_paths = line_paths.to_crs(utm_crs)
    parking = parking.to_crs(utm_crs)
    line_paths_with_parking = line_paths.sjoin_nearest(parking, how='left', max_distance=10, distance_col='distance')

    line_paths_with_parking['parking'] = line_paths_with_parking['distance'].notna()
    line_paths_with_parking = line_paths_with_parking.to_crs('EPSG:4326')

    line_paths = line_paths_with_parking.rename(
        columns={'osm_tags_left': 'osm_tags', 'osm_id_left': 'osm_id', 'osm_type_left': 'osm_type'}
    )

    line_paths = line_paths[['geometry', 'osm_id', 'osm_type', 'osm_tags', 'parking', 'path_sharing']]

    return line_paths


def parallel_parking_filter(geometry_type) -> OhsomeFilter:
    return str(f'geometry:{geometry_type} and amenity=parking and orientation=parallel')
