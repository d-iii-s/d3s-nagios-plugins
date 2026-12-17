import pytest

from d3s.nagios_plugins.check_health import CheckHealth

@pytest.fixture
def mp(mock_plugin):
    mock_plugin.patch_file(
        '/proc/meminfo', """
MemTotal:       16300840 kB
MemFree:         5481024 kB
MemAvailable:    9947436 kB
Buffers:              12 kB
""")
    mock_plugin.patch_file('/proc/loadavg', '0.39 0.79 0.86 1/952 123456\n')
    mock_plugin.patch_process(
        'uptime',
        ' 10:20:30 up 1 day,  2:03,  1 user,  load average: 0.39, 0.79, 0.86')
    return mock_plugin

def test_smoke(mp):
    mp.run(CheckHealth())
    assert mp.get_stdout() == "\n".join([
        "HEALTH OK - up 1 day, 0.79 load, 1 ready tasks|load_15min=0.86 load_1min=0.39 load_5min=0.79 mem_avail_kb=9947436KB mem_total_kb=16300840KB tasks_runnable=1 tasks_total=952",
        "uptime=1 day",
    ])
