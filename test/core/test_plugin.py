from unittest.mock import patch

import pytest
import shapely
from climatoology.base.artifact import Artifact
from climatoology.base.baseoperator import ClimatoologyUserError
from climatoology.base.plugin_info import PluginInfo
from ohsome_py2.client import OhsomeClient

from bikeability.core.input import BikeabilityIndicators


def test_plugin_info_request(operator):
    assert isinstance(operator.info(), PluginInfo)


@pytest.mark.vcr
def test_plugin_compute_request_minimal(
    operator,
    ohsome_client,
    small_aoi,
    expected_compute_input,
    default_aoi_properties,
    compute_resources,
):
    computed_artifacts = operator.compute(
        resources=compute_resources,
        aoi=small_aoi,
        aoi_properties=default_aoi_properties,
        params=expected_compute_input,
    )

    assert len(computed_artifacts) == 6
    for artifact in computed_artifacts:
        assert isinstance(artifact, Artifact)


@pytest.mark.vcr
def test_plugin_compute_request_one_failing(
    operator, ohsome_client, small_aoi, expected_compute_input, default_aoi_properties, compute_resources
):
    def mock_get_parallel_parking(
        aoi: shapely.MultiPolygon,
        ohsome: OhsomeClient,
    ):
        raise ClimatoologyUserError('test')

    with patch(target='bikeability.components.dooring_risk.dooring_artifacts.get_parallel_parking') as mock:
        mock.side_effect = mock_get_parallel_parking
        computed_artifacts = operator.compute(
            resources=compute_resources,
            aoi=small_aoi,
            aoi_properties=default_aoi_properties,
            params=expected_compute_input,
        )
    assert len(computed_artifacts) == 4
    assert compute_resources.artifact_errors == {'Dooring Risk': 'test'}


@pytest.mark.vcr
def test_plugin_compute_request_all_optionals(
    operator,
    expected_compute_input,
    default_aoi,
    default_aoi_properties,
    compute_resources,
    detour_factor_mock,
    slopes_mock,
):
    expected_compute_input = expected_compute_input.model_copy(deep=True)
    expected_compute_input.optional_indicators = {e for e in BikeabilityIndicators}

    computed_artifacts = operator.compute(
        resources=compute_resources,
        aoi=default_aoi,
        aoi_properties=default_aoi_properties,
        params=expected_compute_input,
    )

    assert len(computed_artifacts) == 12
    for artifact in computed_artifacts:
        assert isinstance(artifact, Artifact)
