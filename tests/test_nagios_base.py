import pytest

from d3s.nagios import NagiosPluginBase


class DummyPlugin(NagiosPluginBase):
    """ Dummy plugin for testing the base class. """

    def __init__(self):
        NagiosPluginBase.__init__(self, 'DUMMY')

    def collect(self):
        self.add_perf_data('count', 3)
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
            self.add_perf_data('count', 3)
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
    plugin.add_perf_data('x', 1)
    plugin.add_extra_data('y', 'text')
    with pytest.raises(ValueError):
        plugin.add_extra_data('x', 'text')
    with pytest.raises(ValueError):
        plugin.add_perf_data('y', 2)
