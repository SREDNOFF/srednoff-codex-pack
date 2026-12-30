"""Offline, synthetic target-test receipt example; no filesystem or subprocess.

Run identifiers/module labels below are supplied by the test fixture, never
claimed to be fields embedded in real Maven XML. This is not a report ingestion
library or a substitute for checking an actual Maven run.
"""
from dataclasses import dataclass
import unittest
from xml.etree import ElementTree as ET


@dataclass(frozen=True)
class Report:
    run: str
    module: str
    xml: str


def evidence_status(reports, run, required):
    """Check evidence for one exact (module, class, case); do not grade a suite."""
    module, classname, case = required
    observations = []
    for report in reports:
        if report.run != run or report.module != module:
            continue
        try:
            root = ET.fromstring(report.xml)
        except ET.ParseError:
            return "BLOCKED"
        if root.tag not in {"testsuite", "testsuites"}:
            return "BLOCKED"
        for test in root.iter("testcase"):
            if (test.get("classname"), test.get("name")) != (classname, case):
                continue
            if any(child.tag in {"failure", "error"} for child in test):
                observations.append("FAIL")
            elif any(child.tag == "skipped" for child in test):
                observations.append("BLOCKED")
            else:
                observations.append("PASS")
    if "FAIL" in observations:
        return "FAIL"
    return "PASS" if observations == ["PASS"] else "BLOCKED"


RUN = "fixture-build-02"
MODULE = "warehouse-service"
CLASS = "org.example.warehouse.ReservationIT"
CASE = "retainsStockWhenWriteAborts"
REQUIRED = (MODULE, CLASS, CASE)


def report(*, name=CASE, classname=CLASS, child="", run=RUN, module=MODULE):
    # All strings are fabricated constants from this file, not untrusted XML.
    body = (f'<testsuite tests="1" failures="0" errors="0">'
            f'<testcase classname="{classname}" name="{name}">{child}</testcase>'
            '</testsuite>')
    return Report(run, module, body)


class NamedIntegrationEvidence(unittest.TestCase):
    def assert_status(self, expected, *reports):
        self.assertEqual(evidence_status(reports, RUN, REQUIRED), expected)

    def test_exact_fresh_case(self):
        self.assert_status("PASS", report())

    def test_green_but_unrelated_case(self):
        self.assert_status("BLOCKED", report(name="loadsContext"))

    def test_same_name_in_another_module_or_class(self):
        self.assert_status("BLOCKED", report(module="other-module"),
                           report(classname="org.example.warehouse.OtherIT"))

    def test_stale_pass_does_not_cover_current_run(self):
        self.assert_status("BLOCKED", report(run="fixture-build-01"),
                           report(name="otherCase"))

    def test_skipped_required_case(self):
        self.assert_status("BLOCKED", report(child="<skipped/>"))

    def test_failure_overrides_green_summary(self):
        self.assert_status("FAIL", report(child="<failure/>"))

    def test_error_is_failure(self):
        self.assert_status("FAIL", report(child="<error/>"))

    def test_duplicate_identity_is_ambiguous(self):
        self.assert_status("BLOCKED", report(), report())

    def test_absence_or_malformed_report(self):
        self.assert_status("BLOCKED")
        self.assert_status("BLOCKED", Report(RUN, MODULE, "<testsuite"))


if __name__ == "__main__":
    unittest.main()
