import pytest
from climatoology.base.baseoperator import ClimatoologyUserError

from bikeability.components.utils.utils import IndicatorError


def test_catch_indicator_exceptions_climatoology_error(operator, compute_resources):
    resources = compute_resources.model_copy(deep=True)
    with operator.catch_indicator_exceptions(resources):
        raise IndicatorError(error=ClimatoologyUserError('test'), indicator_name='test-indicator')

    assert resources.artifact_errors == {'test-indicator': 'test'}


def test_catch_indicator_exception_generic_error(operator, compute_resources):
    resources = compute_resources.model_copy(deep=True)
    with operator.catch_indicator_exceptions(resources):
        raise IndicatorError(error=ValueError('test'), indicator_name='test-indicator')

    assert resources.artifact_errors == {'test-indicator': 'Whoops, something went wrong!'}


@pytest.mark.vcr
def test_get_paths(operator, ohsome_client, small_aoi):
    operator.ohsome = ohsome_client
    received_paths = operator.get_paths(small_aoi)

    assert set(received_paths.columns) >= {'osm_id', 'osm_type', 'geometry', 'osm_tags'}
