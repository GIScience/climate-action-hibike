import importlib
import logging
from collections.abc import Callable, Generator
from contextlib import contextmanager
from datetime import timedelta
from functools import partial
from importlib.resources import files
from itertools import chain
from multiprocessing.pool import ThreadPool
from typing import final

import geopandas as gpd
import pandas as pd
import shapely
from climatoology.base.aoi import AreaConstraint
from climatoology.base.baseoperator import (
    AoiProperties,
    Artifact,
    BaseOperator,
    ClimatoologyUserError,
    ComputationResources,
    LanguageAlpha2,
)
from climatoology.base.plugin_info import Concern, CustomAOI, PluginAuthor, PluginInfo, generate_plugin_info
from climatoology.utility.naturalness import NaturalnessUtility
from mobility_tools.settings import ORSSettings, S3Settings
from ohsome_py2.client import OhsomeClient
from shapely import make_valid

from bikeability.components.detour_factors.detour_analysis import compute_detour_factors
from bikeability.components.dooring_risk.dooring_artifacts import compute_dooring_risk
from bikeability.components.naturalness import compute_naturalness
from bikeability.components.path_sharing.path_sharing import categorize_paths
from bikeability.components.path_sharing.path_sharing_artifacts import compute_path_sharing
from bikeability.components.path_sharing.path_summaries import compute_aoi_summary_category
from bikeability.components.slope.slope_analysis import compute_slope
from bikeability.components.smoothness.smoothness_artifacts import compute_smoothness
from bikeability.components.surface_types.surface_types_artifacts import compute_surface_types
from bikeability.components.utils.utils import IndicatorError, check_paths_count_limit, fetch_osm_data, ohsome_filter
from bikeability.core.input import BikeabilityIndicators, ComputeInputBikeability
from bikeability.core.settings import Settings

log = logging.getLogger(__name__)


class OperatorBikeability(BaseOperator[ComputeInputBikeability]):
    def __init__(
        self,
        hibike_settings: Settings,
        naturalness_utility: NaturalnessUtility | None = None,
        ors_settings: ORSSettings | None = None,
        s3_settings: S3Settings | None = None,
        check_size: bool = True,
    ):
        super().__init__()
        version = importlib.metadata.version('bikeability')
        self.ohsome = OhsomeClient(
            user_agent='climate-action-navigator-bikeability/' + version,
            base_url=hibike_settings.ohsome_base_url,
        )
        log.debug('Initialised bikeability operator with ohsome client')

        self.ors_settings = ors_settings
        if self.ors_settings is None:
            log.warning(
                'Initialised bikeability operator without ORS client. In this state detour factors cannot be run'
            )

        else:
            log.debug('Initialised bikeability operator with ors client')

        self.s3_settings = s3_settings
        if self.s3_settings is None:
            log.warning('Initialised bikeability operator without S3 client. In this state slope cannot be run')

        else:
            log.debug('Initialised bikeability operator with s3 client')

        self.naturalness_utility = naturalness_utility
        if self.naturalness_utility is None:
            log.warning(
                'Initialised bikeability operator without naturalness client. In this state naturalness cannot be run'
            )

        else:
            log.debug('Initialised bikeability operator with naturalness client')

        self.check_size = check_size

    def info(self) -> PluginInfo:
        resources_dir = files('bikeability.resources')
        aoi_constraints = [
            [
                AreaConstraint(max_area=750),
            ]
        ]

        info = generate_plugin_info(
            name='hiBike',
            icon=resources_dir / 'info/bike-lane.jpeg',
            authors=[
                PluginAuthor(
                    name='Emily C. Wilke',
                    affiliation='HeiGIT gGmbH',
                    website='https://heigit.org/heigit-team/',
                ),
                PluginAuthor(
                    name='Moritz Schott',
                    affiliation='HeiGIT gGmbH',
                    website='https://heigit.org/heigit-team/',
                ),
                PluginAuthor(
                    name='Veit Ulrich',
                    affiliation='HeiGIT gGmbH',
                    website='https://heigit.org/heigit-team/',
                ),
                PluginAuthor(
                    name='Jonas Kemmer',
                    affiliation='HeiGIT gGmbH',
                ),
                PluginAuthor(
                    name='Fatemeh Rafiei',
                    affiliation='HeiGIT gGmbH',
                    website='https://heigit.org/heigit-team/',
                ),
                PluginAuthor(
                    name='Gefei Kong',
                    affiliation='HeiGIT gGmbH',
                    website='https://heigit.org/heigit-team/',
                ),
                PluginAuthor(
                    name='Satvik Parashar',
                    affiliation='HeiGIT gGmbH',
                    website='https://heigit.org/heigit-team/',
                ),
                PluginAuthor(
                    name='Danielle Gatland',
                    affiliation='HeiGIT gGmbH',
                    website='https://heigit.org/heigit-team/',
                ),
                PluginAuthor(
                    name='Anna Buch',
                    affiliation='HeiGIT gGmbH',
                ),
                PluginAuthor(
                    name='Sebastian Block',
                    affiliation='HeiGIT gGmbH',
                    website='https://heigit.org/heigit-team/',
                ),
            ],
            concerns={Concern.MOBILITY},
            purpose=resources_dir / 'info/purpose.md',
            teaser='Assess the safety, comfort, and attractiveness of cycling infrastructure in an area of interest.',
            methodology=resources_dir / 'info/methodology.md',
            sources_library=resources_dir / 'literature.bib',
            computation_shelf_life=timedelta(weeks=8),
            demo_input_parameters=ComputeInputBikeability(),
            demo_aoi=CustomAOI(
                name='Demo Heidelberg',
                path=resources_dir / 'Heidelberg_AOI.geojson',
            ),
            aoi_constraints=aoi_constraints,
        )
        log.info(f'Return info {info.model_dump()}')
        return info

    def compute(  # dead: disable # type: ignore
        self,
        *,
        resources: ComputationResources,
        aoi: shapely.MultiPolygon,
        aoi_properties: AoiProperties,
        params: ComputeInputBikeability,
        language: LanguageAlpha2 | None = None,
        **kwargs,
    ) -> list[Artifact]:
        log.info(f'Handling compute request: {params.model_dump()} in context: {resources}')

        log.debug('Get the number of line paths which Ohsome will return.')
        if self.check_size:
            check_paths_count_limit(aoi, self.ohsome, 500000)

        paths = self.get_paths(aoi)

        paths = categorize_paths(paths)

        path_sharing: Callable = partial(compute_path_sharing, paths=paths, resources=resources)
        smoothness: Callable = partial(compute_smoothness, paths=paths, resources=resources)
        surface_types: Callable = partial(compute_surface_types, paths=paths, resources=resources)
        dooring_risk: Callable = partial(
            compute_dooring_risk, aoi=aoi, paths=paths, resources=resources, ohsome=self.ohsome
        )
        aoi_category_summary: Callable = partial(
            compute_aoi_summary_category, aoi=aoi, paths=paths, resources=resources
        )

        tasks = [path_sharing, smoothness, surface_types, dooring_risk, aoi_category_summary]

        if BikeabilityIndicators.NATURALNESS in params.optional_indicators:
            naturalness = partial(
                compute_naturalness,
                resources=resources,
                aoi=aoi,
                paths=paths,
                naturalness_utility=self.naturalness_utility,
            )
            tasks.append(naturalness)

        if BikeabilityIndicators.DETOUR_FACTORS in params.optional_indicators:
            detour_factors = partial(
                compute_detour_factors, resources=resources, paths=paths, aoi=aoi, ors_settings=self.ors_settings
            )
            tasks.append(detour_factors)

        if BikeabilityIndicators.SLOPE in params.optional_indicators:
            slope = partial(compute_slope, resources=resources, paths=paths, s3_settings=self.s3_settings)
            tasks.append(slope)

        with self.catch_indicator_exceptions(resources):
            with ThreadPool(processes=4) as pool:
                results: list[list[Artifact] | None] = pool.map(lambda f: f(), tasks)

        results_without_failures = filter(lambda x: x is not None, results)
        artifacts = [artifact for artifact in chain.from_iterable(results_without_failures)]
        return artifacts

    @final
    @staticmethod
    @contextmanager
    def catch_indicator_exceptions(computation_resources: ComputationResources) -> Generator[None, None, None]:
        """
        Catch any IndicatorErrors in the statements within this context manager, without failing. If the inner code fails,
        update the dictionary of `resources.artifact_errors` to include an item with:
        - key: `indicator_name`
        - value: error message if the exception wrapped by `IndicatorError` is of type `ClimatoologyUserError` (otherwise a generic string)

        Use it as, for example `with catch_indicator_exceptions(computation_resources=resources):

        :param computation_resources: the `ComputationResources` containing computation-specific attributes.
        """
        try:
            yield
        except IndicatorError as e:
            if isinstance(e.error, ClimatoologyUserError):
                msg = str(e.error)
            else:
                msg = 'Whoops, something went wrong!'
            computation_resources.artifact_errors[e.indicator_name] = msg
            log.error(f'{e.indicator_name} computation failed', exc_info=e)

    def get_paths(self, aoi: shapely.MultiPolygon) -> gpd.GeoDataFrame:
        log.debug('Extracting paths')

        line_paths = fetch_osm_data(aoi, ohsome_filter('line'), self.ohsome)
        polygon_paths = fetch_osm_data(aoi, ohsome_filter('polygon'), self.ohsome)

        invalid_line = ~line_paths.is_valid
        line_paths.loc[invalid_line, 'geometry'] = line_paths.loc[invalid_line, 'geometry'].apply(make_valid)
        invalid_polygon = ~polygon_paths.is_valid
        polygon_paths.loc[invalid_polygon, 'geometry'] = polygon_paths.loc[invalid_polygon, 'geometry'].apply(
            make_valid
        )

        paths = pd.concat(
            [
                line_paths[~line_paths.geom_type.isin(['Point', 'MultiPoint'])],
                polygon_paths[~polygon_paths.geom_type.isin(['Point', 'MultiPoint'])],
            ],
            ignore_index=True,
        )

        return paths  # type: ignore
