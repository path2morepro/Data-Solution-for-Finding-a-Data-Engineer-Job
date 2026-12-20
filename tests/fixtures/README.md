Fake input files for CI. They have the right shape but no ads, so dbt can build
empty tables and run the unit tests without Azure. Only `--target ci` reads them.
