(release)=

# Release

:::{div} sd-text-muted
Tag a release and publish the package through GitHub Actions.
:::

Building Python packages and publishing to PyPI is automated using the GHA
workflow `release-pypi.yml`. See the {ref}`contributing guidelines
<contributing>` for the development environment.

To release the package, exercise those steps:

1. Edit `CHANGELOG.md`, designating a new version, moving the `[Unreleased]`
   entries under the new version heading and updating the comparison links.
   Commit the file using a commit message like `Release v4.1.1`.

2. {ref}`Run the live canary by hand <live-canary>` on `main`, and check that it
   passes. No other CI run calls live OPS.

3. Create a tag using the new version, including a `v` prefix:

   ```shell
   git tag v4.1.1
   ```

4. Push to remote:

   ```shell
   git push && git push --tags
   ```

For local packaging checks, the Makefile also provides:

```shell
make sdist          # build a source distribution
make release-test   # build and upload to TestPyPI
make release        # build and upload to PyPI
```
