import pytest

from d3s.nagios import NagiosPluginBase


class DummyPlugin(NagiosPluginBase):
    """ Dummy plugin for testing the base class. """

    def __init__(self):
        NagiosPluginBase.__init__(self, 'DUMMY')

    def collect(self):
        self.add_perf_data('count', 3, '')
        self.add_extra_data('name', 'alpha')
        self.add_extra_data('enabled', True)
        self.set_message_from_data('{name} has {count} items')


def test_message_uses_extra_and_perf_data(mock_plugin):
    mock_plugin.run(DummyPlugin())
    assert mock_plugin.get_stdout().split('\n')[0] == "DUMMY OK - alpha has 3 items|count=3"


def test_extra_data_is_reported_as_long_output(mock_plugin):
    mock_plugin.run(DummyPlugin())
    assert mock_plugin.get_stdout().split('\n')[1:] == ["enabled=true", "name=alpha"]


def test_no_extra_data_means_single_line(mock_plugin):
    class OnlyPerf(DummyPlugin):
        """ Dummy plugin without extra data. """

        def collect(self):
            self.add_perf_data('count', 3, '')
            self.set_message('fine')
    mock_plugin.run(OnlyPerf())
    assert mock_plugin.get_stdout() == "DUMMY OK - fine|count=3"


def test_get_data_reads_both():
    plugin = DummyPlugin()
    plugin.collect()
    assert plugin.get_data('count') == 3
    assert plugin.get_data('name') == 'alpha'
    assert plugin.get_extra_data('name') == 'alpha'
    assert plugin.get_perf_data('count') == 3
    with pytest.raises(KeyError):
        plugin.get_data('missing')


def test_extra_and_perf_data_names_cannot_clash():
    plugin = DummyPlugin()
    plugin.add_perf_data('x', 1, '')
    plugin.add_extra_data('y', 'text')
    with pytest.raises(ValueError):
        plugin.add_extra_data('x', 'text')
    with pytest.raises(ValueError):
        plugin.add_perf_data('y', 2, '')


@pytest.mark.parametrize("value", ["text", None, True, [1]])
def test_perf_data_must_be_numeric(value):
    with pytest.raises(ValueError):
        DummyPlugin().add_perf_data('x', value, '')


@pytest.mark.parametrize("unit", ["kB", "bytes", None])
def test_perf_data_unit_must_be_valid(unit):
    with pytest.raises(ValueError):
        DummyPlugin().add_perf_data('x', 1, unit)


@pytest.mark.parametrize("value", [1, 1.5, "1", "0.79", "-3"])
def test_perf_data_accepts_numbers(value):
    DummyPlugin().add_perf_data('x', value, '')


def test_perf_data_format():
    plugin = DummyPlugin()
    plugin.add_perf_data('plain', 3, '')
    plugin.add_perf_data('with_unit', "0.79", 's')
    plugin.add_perf_data('whole_float', 12.0, 'B')
    plugin.add_perf_data('thresholds', 5, '%', warn=10, crit='20:30', minimum=0, maximum=100)
    plugin.add_perf_data('only_crit', 5, 'MB', crit=7)
    plugin.add_perf_data('quoted label', 1, '')
    plugin.add_perf_data("it's", 1, '')
    assert plugin.format_perf_data_() == "|" + " ".join([
        "'it''s'=1",
        "only_crit=5MB;;7",
        "plain=3",
        "'quoted label'=1",
        "thresholds=5%;10;20:30;0;100",
        "whole_float=12B",
        "with_unit=0.79s",
    ])


def test_no_perf_data_means_no_separator():
    assert DummyPlugin().format_perf_data_() == ""
