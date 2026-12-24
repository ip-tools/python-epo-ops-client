(installation)=

# Installation

:::{div} sd-text-muted
Install python-epo-ops-client from PyPI or a development checkout.
:::

python-epo-ops-client supports the Python versions declared in the package
metadata, from Python 3.6 through Python 3.15. The CI matrix currently tests
Python 3.8 and 3.11 to 3.15 on Linux, and Python 3.15 on Windows.

## Install from PyPI

Install the package into your active Python environment:

```shell
pip install python-epo-ops-client
```

Upgrade an existing installation:

```shell
pip install --upgrade python-epo-ops-client
```

## Install from a development checkout

To work on the package itself, clone the repository, create a virtual
environment, and install the development, documentation, and test extras:

```shell
git clone https://github.com/ip-tools/python-epo-ops-client
cd python-epo-ops-client
python3 -m venv .venv
source .venv/bin/activate
make install-develop
```

See {ref}`Contributing <contributing>` and the {ref}`development sandbox
<development-sandbox>` for OPS account setup and test instructions.

## Verify the installation

```shell
python -c "import epo_ops; print(epo_ops.__version__)"
```

## Dependencies

The package installs `requests`, `python-dateutil`, `six`, `platformdirs`,
`portalocker`, and `dogpile.cache` with bounded version ranges declared in
`pyproject.toml`.
