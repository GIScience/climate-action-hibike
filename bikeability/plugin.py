import logging
from argparse import ArgumentParser
from enum import StrEnum
from pathlib import Path

from climatoology.app.plugin import run_standalone_computation, start_plugin
from climatoology.app.settings import CABaseSettings
from climatoology.utility.naturalness import NaturalnessUtility
from mobility_tools.settings import ORSSettings, S3Settings

from bikeability.core.input import BikeabilityIndicators, ComputeInputBikeability
from bikeability.core.operator_worker import OperatorBikeability
from bikeability.core.settings import Settings

log = logging.getLogger(__name__)


class CLICommand(StrEnum):
    START = 'start'
    COMPUTE = 'compute'


def create_parser() -> ArgumentParser:
    parser = ArgumentParser()

    subparsers = parser.add_subparsers(dest='command', required=True, title=None, description='Run the analysis tool')

    start_parser = subparsers.add_parser(
        CLICommand.START,
        help='Start plugin within the Climate Action Platform infrastructure',
        description='Starts the plugin expecting the Climate Action Platform to be up and running and all connection details configured. '
        'See the README for details.',
    )
    start_parser.set_defaults(func=start_plugin)

    compute_parser = subparsers.add_parser(
        CLICommand.COMPUTE,
        help='Run a single computation in standalone mode',
        description='Runs an analysis computation locally using following input parameters. '
        'See the README for more information on the input.',
    )
    compute_parser.add_argument(
        '--aoi-file',
        type=Path,
        default=Path('resources/aoi-template.geojson'),
        help='The GeoJSON file containing the AOI geometry. '
        'It needs to contain a single geojson feature with a MultiPolygon geometry and at least the properties '
        '"name" and "id"',
    )
    compute_parser.add_argument(
        '--output-dir',
        type=Path,
        default=None,
        help='The directory where the output should be written. '
        'Defaults to results/<now-timestamp>-<aoi-name>-<random_id>',
    )
    compute_parser.add_argument(
        '--optional-indicators',
        choices=BikeabilityIndicators,
        nargs='+',
        default=[],
        help='The optional indicator or indicators to compute.',
    )
    compute_parser.set_defaults(func=run_standalone_computation)

    return parser


def main():
    # we require the user to set the settings via a .env.base file or via env variables
    # noinspection PyArgumentList
    base_settings = CABaseSettings()
    logging.basicConfig(level=base_settings.log_level, format=f'Startup: {base_settings.log_format}')

    parser = create_parser()
    args = parser.parse_args()

    settings = Settings()
    ors_settings = ORSSettings()
    s3_settings = S3Settings()
    naturalness_utility = NaturalnessUtility(
        base_url=f'http://{settings.naturalness_host}:{settings.naturalness_port}{settings.naturalness_path}',
    )
    operator = OperatorBikeability(settings, naturalness_utility, ors_settings, s3_settings)

    log.info(f'Running plugin: {operator.info().name}')
    kwargs = {}
    if args.command == CLICommand.COMPUTE:
        kwargs = {
            'params': ComputeInputBikeability(optional_indicators=args.optional_indicators),
            'aoi_file': args.aoi_file,
            'output_dir': args.output_dir,
        }

    args.func(operator=operator, **kwargs)


if __name__ == '__main__':
    main()
