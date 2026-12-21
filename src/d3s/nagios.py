#!/usr/bin/env python3

#
# Copyright 2019 Vojtech Horky
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

"""
Nagios-releated utilities.
"""

import argparse
import json
import re
import subprocess
import sys
import urllib.request


class NagiosPluginBase:
    """
    Base class for Nagios plugins.

    Note that this class offers a lot of functionality that could be
    better implemented in standalone modules. But packing it all into
    one class make the implementation of individual plugins much faster.
    """

    STATUS_NAMES = ['OK', 'WARNING', 'CRITICAL', 'UNKNOWN']

    REQUIRED_PARAMETER = object()

    # Units of measurement allowed in Nagios performance data.
    PERF_UNITS = ('', 's', 'ms', 'us', '%', 'B', 'KB', 'MB', 'GB', 'TB', 'c')

    def __init__(self, name):
        self.name_ = name
        self.status_ = 0
        self.message_ = "empty message"
        self.perf_data_ = {}
        self.extra_data_ = {}
        self.params = {}

    def add_switch(self, dest, param_name):
        self.add_param(dest, False, param_name, 'SWITCH')

    def add_param(self, dest, default_value, param_name, type=None):
        if type is None:
            if isinstance(default_value, float):
                type = float
            if isinstance(default_value, int):
                type = int
        self.params[param_name] = {
            'dest': dest,
            'type': type,
            'required': default_value is NagiosPluginBase.REQUIRED_PARAMETER,
        }
        setattr(self, dest, default_value)


    def collect(self):
        """ Called from run() to actually collect monitored information. """
        raise NotImplementedError("Re-implement in subclass!")

    def add_perf_data(self, name, value, unit, warn=None, crit=None, minimum=None, maximum=None):
        """
        Add Nagios performance data.

        The value must be numeric and the unit one of PERF_UNITS (use '' for
        none). Warning/critical thresholds and bounds are optional.
        """
        self.check_name_is_free_(name, self.extra_data_)
        if unit not in NagiosPluginBase.PERF_UNITS:
            raise ValueError(f"performance data {name!r} has invalid unit {unit!r}")
        if isinstance(value, bool):
            raise ValueError(f"performance data {name!r} must be numeric, got {value!r}")
        try:
            float(value)
        except (TypeError, ValueError):
            raise ValueError(f"performance data {name!r} must be numeric, got {value!r}") from None
        self.perf_data_[name] = {
            'value': value,
            'unit': unit,
            'warn': warn,
            'crit': crit,
            'min': minimum,
            'max': maximum,
        }

    def get_perf_data(self, name):
        """ Get performance data. """
        return self.perf_data_[name]['value']

    def add_extra_data(self, name, value):
        """
        Add data that is not performance data.

        It can be used in the status message and is reported in the long
        output, but not as performance data.
        """
        self.check_name_is_free_(name, self.perf_data_)
        self.extra_data_[name] = value

    def get_extra_data(self, name):
        """ Get extra data. """
        return self.extra_data_[name]

    def get_data(self, name):
        """ Get extra or performance data. """
        if name in self.extra_data_:
            return self.extra_data_[name]
        return self.get_perf_data(name)

    def check_name_is_free_(self, name, other_data):
        """ Extra and performance data share a namespace (the message uses both). """
        if name in other_data:
            raise ValueError(f"data item {name!r} already used as the other kind of data")

    def set_message(self, msg):
        """ Set the main plugin message. """
        self.message_ = msg

    def set_message_from_data(self, msg):
        """ Set the main plugin message with {placeholders} from extra and perf data. """
        perf_values = {name: item['value'] for name, item in self.perf_data_.items()}
        self.set_message(msg.format(**self.extra_data_, **perf_values))

    def worsen_to_warning(self):
        """ Final plugin status would be warning or worse. """
        if self.status_ == 0:
            self.status_ = 1

    def worsen_to_critical(self):
        """ Final plugin status would be critical. """
        if (self.status_ == 0) or (self.status_ == 1):
            self.status_ = 2

    # pylint: disable=no-self-use
    def read_file(self, filename):
        """ Read given file and return list of its lines (rstripped). """
        with open(filename, "r") as inp:
            for line in inp:
                yield line.rstrip()

    # pylint: disable=no-self-use
    def read_command_output(self, cmd):
        """ Run given command and return list of lines on stdout (rstripped). """
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL) as proc:
            for line in proc.stdout:
                yield line.decode('utf-8').rstrip()
            proc.wait()

    # pylint: disable=no-self-use
    def make_http_get_json(self, url):
        req = urllib.request.Request(
            url,
            headers={
                'Accept': 'application/json'
            },
        )

        response = urllib.request.urlopen(req)
        text = response.read().decode('utf-8')
        return json.loads(text)


    def get_endoflife_info(self, product, release):
        base_url = f"https://endoflife.date/api/v1/products/{product}/releases/"
        current = self.make_http_get_json(base_url + str(release))
        latest = self.make_http_get_json(base_url + "latest")
        return {
            'product': product,
            'release': str(current['result']['label']),
            'latest': str(latest['result']['label']),
            'is_maintained': current['result']['isMaintained'],
        }


    # pylint: disable=no-self-use
    def grep_lines(self, regexp, lines):
        """ Return lines matching regular expression. """
        for line in lines:
            res = regexp.search(line)
            if res is not None:
                yield res

    # pylint: disable=no-self-use
    def non_empty_lines(self, lines):
        """ Return only non-empty lines (after strip) """
        for line in lines:
            if line.strip() != "":
                yield line


    def contains_line(self, regexp, lines):
        """ Returns whether some line matches regular expression. """
        try:
            next(self.grep_lines(regexp, lines))
            return True
        except StopIteration:
            return False

    def get_help_text(self):
        parts = self.__doc__.split("\n===\n", 2)
        if len(parts) == 1:
            return (parts[0], parts[0])
        else:
            return (parts[0], parts[1])

    def process_args(self):
        prolog, epilog = self.get_help_text()

        parser = argparse.ArgumentParser(
            description=prolog,
            epilog=epilog,
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )
        for param_name, info in self.params.items():
            if info['type'] == 'SWITCH':
                parser.add_argument(
                    param_name,
                    dest=info['dest'],
                    default=None,
                    action='store_true',
                    required=False,
                )
            else:
                parser.add_argument(
                    param_name,
                    dest=info['dest'],
                    default=None,
                    type=info['type'],
                    required=info['required'],
                )
        args = parser.parse_args()
        for param_name, info in self.params.items():
            val = getattr(args, info['dest'])
            if val is not None:
                setattr(self, info['dest'], val)

    def run(self, terminate=False):
        """ Main of the plugin that does the work. """
        self.process_args()
        self.collect()
        status_name = NagiosPluginBase.STATUS_NAMES[self.status_]
        print("{name} {status} - {message}{perf}".format(
            name=self.name_,
            status=status_name,
            message=self.message_,
            perf=self.format_perf_data_()))
        for line in self.format_extra_data_():
            print(line)
        if terminate:
            sys.exit(self.status_)

    def format_perf_data_(self):
        """ Formats performance data in the Nagios format (space-separated). """
        if not self.perf_data_:
            return ""
        res = []
        for key in sorted(self.perf_data_.keys()):
            item = self.perf_data_[key]
            label = key
            if re.search("[\\s=']", label):
                label = "'{}'".format(label.replace("'", "''"))
            fields = [
                "{}{}".format(self.format_perf_number_(item['value']), item['unit']),
                self.format_perf_number_(item['warn']),
                self.format_perf_number_(item['crit']),
                self.format_perf_number_(item['min']),
                self.format_perf_number_(item['max']),
            ]
            while len(fields) > 1 and fields[-1] == '':
                fields.pop()
            res.append("{}={}".format(label, ";".join(fields)))
        return "|{}".format(" ".join(res))

    # pylint: disable=no-self-use
    def format_perf_number_(self, value):
        """ Formats a number (or a Nagios range) for performance data. """
        if value is None:
            return ""
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return str(value)

    def format_extra_data_(self):
        """ Formats extra data as lines of the long output. """
        for key in sorted(self.extra_data_.keys()):
            value = self.extra_data_[key]
            if isinstance(value, bool):
                value = str(value).lower()
            yield "{}={}".format(key, value)
