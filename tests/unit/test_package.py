from importlib.metadata import version

import sqladmin_oat


def test_the_version_is_that_of_the_package():
    assert sqladmin_oat.__version__ == version("sqladmin-oat")
