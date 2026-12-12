"""Чистка живой базы 12.12 перед показом: та же защита, что у 0003."""

from importlib import import_module

from alerts.test_wipe import WipeLiveDataTests

wipe = import_module("alerts.migrations.0004_wipe_live_data_12dec").wipe


class WipeLiveData12DecTests(WipeLiveDataTests):
    wipe = staticmethod(wipe)
