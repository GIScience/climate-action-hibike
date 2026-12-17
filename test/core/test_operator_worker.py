import pytest
from climatoology.base.baseoperator import ClimatoologyUserError

from bikeability.components.utils.utils import IndicatorError


def test_catch_indicator_exceptions_climatoology_error(operator, compute_resources):
    resources = compute_resources.model_copy(deep=True)
    indicator_failures = [
        IndicatorError(error=ClimatoologyUserError('test'), indicator_name='test-climatoology'),
        IndicatorError(error=ValueError('test'), indicator_name='test-generic'),
    ]
    operator.record_indicator_exceptions(resources=resources, indicator_failures=indicator_failures)

    assert resources.artifact_errors == {'test-climatoology': 'test', 'test-generic': 'Whoops, something went wrong!'}


@pytest.mark.vcr
def test_get_paths(operator, ohsome_client, small_aoi):
    operator.ohsome = ohsome_client
    received_paths = operator.get_paths(small_aoi)

    assert set(received_paths.columns) >= {'osm_id', 'osm_type', 'geometry', 'osm_tags'}
