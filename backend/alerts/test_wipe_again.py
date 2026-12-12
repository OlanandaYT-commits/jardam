"""Повторная чистка живой базы 12.12: та же защита, что у 0003."""

from importlib import import_module

from alerts.test_wipe import WipeLiveDataTests

wipe = import_module("alerts.migrations.0005_wipe_live_data_again").wipe


class WipeLiveDataAgainTests(WipeLiveDataTests):
    wipe = staticmethod(wipe)
