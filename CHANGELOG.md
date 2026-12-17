# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project mostly adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/compare/3.2.0...main)

### Changed

- Reintroduce path count check for AOI Size limit ([#186](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/186))
- Set aoi size limit to area of bounding box of Cologne (roughly) ([#185](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/185))
- Update to mobility-tools v4 and openrouteservice v2.4 changed the base url schema for openrouteservice to default to `https://api.heigit.org`. Some endpoints require prepending `\openrouteservice` to their path, this should not be part of custom base urls to the public instance.
- Reduce the resolution of the detour factors from h3 level 10 to level 9  ([#199](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/199))
- Speed `merge_similar_slopes` up based on implementation in mobility-tools ([#198](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/198))
- Parallelize the execution of all indicator code ([#200](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/169))

### Removed
- Remove the ohsome feature flag and use only ohsome v2
- Remove `merge_similar_slopes` and implement it in mobility-tools 4.1.0 ([#198](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/198))

### Fixed
- Use separate color for PathSharing.CarsWithUnknownSpeed([#169](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/169))
- Give error message for all indicator errors ([#191](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/191))
- Fix CI to use buildah instead of k8s

### Added
- Standalone mode

## [3.2.0](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/releases/3.2.0) - 2026-10-15

### Changed
- Assume service roads are not intended bike infrastructure if they aren't explicitly marked as cycling accessible or if their purpose makes them suitable for bike access ([#172](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/172))
- Reduced size of docker image by using python-slim, multi-stage build, and including only the required files
- Update dockerfile to simplify and correct poetry installing location
- Added data source to methodology for Greenness
- Added actual plugin authors
- Merged path sharing category for shared with cars up to 15km/h into shared with cars up to 30 km/h ([#160](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/160))
- Reworked colour assignment through the various categorical artifacts based on the base class `ColorCategories`
- Changed colour of category shared with cars of unknown speed to match the highest speed category

### Fixed
- Changed description of dooring risk indicator to match categories
- Fix the greenness indicator failure caused by nan values ([#176](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/176))

## [3.1.0](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/releases/3.1.0) - 2026-09-09

### Added
- Stacked bar chart artifact with distribution of dooring risk ([#161](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/161))
- Option to use ohsome API v2 (by setting `FEATURE_FLAG_OHSOME2` and `OHSOME_BASE_URL`) ([#168](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/168))
- AOI area constraint ([#167](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/167))

### Changed
- Rename value of DooringRiskCategory.DOORING_SAFE from "safe_route" to "no_dooring" ([#159](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/159))
- Updated ohsome-py2 to use the latest ohsome v2 API schema ([#168](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/168))
- Updated climatoology to 7.4.1
- Updated mobility-tools to 3.0.0
- Renamed settings in `.env.base_template` and `.env.s3_template` in line with changes in mobility-tools and climatoology

### Removed
- Remove approvaltests
- Path count limit check

## [3.0.3](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/releases/3.0.3) - 2026-07-08

### Fixed
- Catch 413 error and also handle unknown ohsome
  errors ([#117](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/117))

## [3.0.2](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/releases/3.0.2) - 2026-06-25

### Fixed
- Make sure `OperatorWorker.compute` correctly overrides climatoology method


## [3.0.1](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/releases/3.0.1) - 2026-06-24

### Fixed

- Update to climatoology v 7.2.0 to fix bug with non-display columns in pmtiles.

## [3.0.0](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/releases/3.0.0) - 2026-06-24

### Added
- New slope indicator showing slopes for bikeable paths ([#89](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/89))
- [Documentation](docs/environment_variables.md) for the available config options ([#138](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/138))

### Changed
- Improved methodology for detour factors
- make it possible to run the plugin without initializing settings for components that are optional, and raise errors if those optional components are computed without the initialized settings
- resources are now part of the package folder, and can be accessed from a packaged version of bikeability. Usages of `pathlib.Path` in the package were changed to using `importlib.resources.path` contexts or read using the methods provided by `importlib`.
- test resources now live in the test folder and not with general package resources
- Add relation of plugin to climate action to plugin description ([#140](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/140))
- results are now only cached for 8 weeks instead of half a year ([#106](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/106))
- OSM Ids are now also carried forward in naturalness ([#114](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/114))
- `check_paths_count_limit` now raises an `InputValidationError` instead of a `ClimatoologyUserError` ([#137](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/137))
- Mark naturalness on paths in tunnels as 0 ([#134](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/134))
- Renamed Path Categories to Path Sharing, updated file structure and descriptions accordingly ([#144](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/144))
- Revamped Path Sharing 'Requires Dismount' to only include physical barriers requiring dismount. Paths with legal requirements to dismount are categorised as Pedestrian now ([#135](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/135))

### Fixed
- Paths no longer show up as REQUIRES DISMOUNT if they have access requirements that make it impossible to bike there in the first place ([#124](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/124))
- Removed references to walking from naturalness description ([#130](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/130))

### Removed
- Removed the recategorization of paths in 5m buffer of zebra crossings to requires dismount ([#135](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/work_items/135))

## [2.0.2](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/releases/2.0.2) - 2026-03-02

### Fixed
- Labels of features now match labels in the legend,
  enabling ([webapp #162](https://gitlab.heigit.org/climate-action/web-app/-/issues/162))

## [2.0.1](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/releases/2.0.1) - 2026-02-23

### Fixed
- Clipping bug in greenness computation is fixed now by removing the necessity to clip again on artifact creation ([#109](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/109))

### Changed
- Polygon Paths and Line Paths are now only separated where functionally necessary, in other places they are kept together.
- Updated to python 3.13 and climatoology 7.0.3
- Updated to ohsome-filter-to-sql 0.3.0
- Updated greenness description to match artifact name and hiWalk
- Rename path categories and related artifact titles for better clarity ([#81](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/81))
- Raise a `ClimatoologyUserError` if there's an error with Ohsome ([#117](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/117))
- Update mobility-tools to v2.0.0 and update descriptions to match the updated methodology

### Removed
- all the shenanigans around accessing a private climatoology repository because that is now public

## [2.0.0](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/releases/2.0.0) - 2025-11-10

### Changed

- Added more tests for separate OSM Parking requests ([#40](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/40))
- Added commit hash to docker files and ci for development environment builds ([#83](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/83))
- Added pytest-coverage to project and ci ([#82](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/82))
- Update ruff config and pre-commit-hooks for dev setup ([#54](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/82))
- Remove Kaniko from build processs ([#95](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/95))
- Add teaser to plugin and restore the previous purpose
- Update the colors of surface types in hiBike to match hiWalk ([#94](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/94))
- Tests for ohsome filter functions now rely on validation of their grammar by ohsome-filter-to-sql instead of approving filters in plain text ([#100]((https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/100)))
- Move PathCategoryFilters from a class to a module ([#98](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/98))
- Harden maxspeed filters and move them to a separate function ([#99](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/99))
- Handle maxspeed tags in mph ([#103](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/103))
- Added "shared with cars of unknown speed" category to path categories ([#86](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/86))
- Added 'maxspeed:backward' tag to maxspeed filters ([#102](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/102))
- Update the colors of surface types in hiBike to match hiWalk ([#94](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/94))
- Update result size (paths count) check method and directly request ohsome element count api([#104](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/104))
- Remove network requests from dooring risk tests
- Remove netwokr requests from smoothness test
- Refactor to match standard plugin layout ([#87](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/87))

### Added
- Port Detour Factors from Hiwalk ([#96])(https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/96)
- Add greenness(naturalness) indicator into hiBike ([#38](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/38))
- Add histogram for greenness and summary chart for path categories ([#97](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/97))

## [1.1.5](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/releases/1.1.5) - 2025-06-04

### Changed

- Updated climatoology to 6.4.2

## [1.1.4](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/releases/1.1.4)

### Changed
- Now public transport platforms are consistently categorized as "Requires dismounting" ([#74](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/74))
- To avoid cluttering map display and distracting from gaps in the public cycling path network, hiBike now excludes indoor paths from data requested from OSM and hides from view all paths with restricted public access ((#73)[https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/73])
- Change color maps for legends ([#75](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/75))
- Make path category labeling more consistent with hiWalk
- Update general methodology ([#76](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/76))

### Fixed
- Computation now also works if there are no polygon paths in the area ([#77](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/77))
- Fix invalid path geometries ([#84](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/84))

## [1.1.3](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/releases/1.1.3)

### Changed
- New icon simplified icon
- More concise description of the assessment tool

## [1.1.0](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/releases/1.1.0)

### Changed
- Tool name from 'Bikeability' to 'hiBike' ([#65](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/65))
- Description of the dooring risk ([#58](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/58))
- Description of the surface types ([#62](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/62))
- Classify paths with restricted access as "not bikeable" so that they are displayed in the map of bikeable path categories ([#63](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/63))

- Updated Climatoology to 6.4.0
- Include demo_input_parameters in operator worker file


### Added
- Functionality to re-categorise geometries that match with zebra crossing nodes to require
  dismounting([#22](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/22))
- Check to ensure that the number of path segments in the AOI does not exceed 500,000 ([#67](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/67))

### Removed
- Unused user input parameters ([#48](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/48))

## [1.0.0](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/releases/1.0.0)

### Removed

- Removed legacy feature "boost_route_members" ([#37](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/37))

### Changed

- Modified ohsome filters to keep information on ways with restricted access and footpaths without designated bike access ([#19](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/19))


- Refactored operator_worker.py to outsource the functions for calculating indicators [(!26)](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/merge_requests/26)
- Refactored utils.py to outsource classes and functions for specific indicators to indicator files [(!28)](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/merge_requests/28)
- `get_qualitative_color()` is now category agnostic, as long as the unknown/missing data category has the value `'unknown'` [(!28)](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/merge_requests/28)
- Updated to climatoology 6.0.2

### Added

- Added smoothness indicator ([#35](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/35))
- Added surface type indicator ([#34](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/34))
- Added dooring risk indicator ([#32](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/32))
- Added shadow PathCategories and mechanisms to ignore these categories for artifact building ([#19](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/19)).

## [Demo](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/compare/main...demo?from_project_id=914&straight=true)

### Changed
- First full set of bikeable path categories based on the share with other road users ([#7](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/7), [#17](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/17), [#20](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/20), [#25](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/25))

### Added
- Description of the plugin and path category indicator ([#9](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/9), [#15](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/issues/15))



## [Dummy](https://gitlab.heigit.org/climate-action/plugins/bikeability/-/tree/e125efcd136567c554ee7bbf6f67c8366aae9a55) 2024-10-02

### Changed

- Complete revision of repository to create a dummy based on the walkability functionality.

