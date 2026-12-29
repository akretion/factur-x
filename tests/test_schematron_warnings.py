import os
import unittest
from unittest.mock import MagicMock, patch

from facturx import xml_check_schematron

current_dir = os.path.dirname(os.path.abspath(__file__))

SVRL_HEADER = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<svrl:schematron-output xmlns:svrl="http://purl.oclc.org/dsdl/svrl">'
)
SVRL_FOOTER = "</svrl:schematron-output>"


def _mock_saxon_response(svrl_body):
    response = MagicMock()
    response.status_code = 200
    response.text = f"{SVRL_HEADER}{svrl_body}{SVRL_FOOTER}"
    return response


class TestSchematronWarnings(unittest.TestCase):
    def _load_fixture(self, filename):
        path = os.path.join(current_dir, "fixtures/xml", filename)
        with open(path, "rb") as xml_file:
            return xml_file.read()

    def test_cii_warning_only_does_not_raise(self):
        xml_bytes = self._load_fixture("factur-x-en16931.xml")
        svrl_body = (
            '<svrl:failed-assert test="false" id="FX-SCH-A-000372" flag="warning" '
            'location="/rsm:CrossIndustryInvoice/rsm:SupplyChainTradeTransaction/'
            'ram:ApplicableHeaderTradeDelivery">'
            "<svrl:text>[PEPPOL-EN16931-R008]-Document MUST not contain empty "
            "elements. (still status warning)</svrl:text>"
            "</svrl:failed-assert>"
        )
        with patch(
            "facturx.facturx.requests.post",
            return_value=_mock_saxon_response(svrl_body),
        ):
            with self.assertLogs("factur-x", level="WARNING") as logs:
                result = xml_check_schematron(
                    xml_bytes, flavor="factur-x", level="en16931"
                )
        self.assertTrue(result)
        self.assertTrue(
            any("PEPPOL-EN16931-R008" in msg for msg in logs.output),
            f"Expected warning to be logged, got: {logs.output}",
        )

    def test_ubl_warning_only_does_not_raise(self):
        xml_bytes = self._load_fixture("ubl-21-en16931.xml")
        svrl_body = (
            '<svrl:failed-assert test="false" id="UBL-CR-397" flag="warning" '
            'location="/ubl:Invoice/cac:Delivery/cac:DeliveryParty">'
            "<svrl:text>[UBL-CR-397]-A UBL invoice should not include the "
            "DeliveryParty PartyLegalEntity</svrl:text>"
            "</svrl:failed-assert>"
        )
        with patch(
            "facturx.facturx.requests.post",
            return_value=_mock_saxon_response(svrl_body),
        ):
            with self.assertLogs("factur-x", level="WARNING") as logs:
                result = xml_check_schematron(
                    xml_bytes, flavor="ubl-2.1-invoice", level="en16931"
                )
        self.assertTrue(result)
        self.assertTrue(any("UBL-CR-397" in msg for msg in logs.output))

    def test_mixed_warning_and_fatal_raises_only_fatal(self):
        xml_bytes = self._load_fixture("factur-x-en16931.xml")
        svrl_body = (
            '<svrl:failed-assert test="false" id="FX-WARN" flag="warning" '
            'location="/a">'
            "<svrl:text>Non-fatal warning rule</svrl:text>"
            "</svrl:failed-assert>"
            '<svrl:failed-assert test="false" id="FX-FATAL" flag="fatal" '
            'location="/b">'
            "<svrl:text>Fatal business rule failure</svrl:text>"
            "</svrl:failed-assert>"
        )
        with patch(
            "facturx.facturx.requests.post",
            return_value=_mock_saxon_response(svrl_body),
        ):
            with self.assertLogs("factur-x", level="WARNING") as logs:
                with self.assertRaises(Exception) as ctx:
                    xml_check_schematron(
                        xml_bytes, flavor="factur-x", level="en16931"
                    )
        err_text = str(ctx.exception)
        self.assertIn("1 errors found", err_text)
        self.assertIn("Fatal business rule failure", err_text)
        self.assertNotIn("Non-fatal warning rule", err_text)
        self.assertTrue(any("Non-fatal warning rule" in msg for msg in logs.output))

    def test_missing_flag_still_raises(self):
        xml_bytes = self._load_fixture("order-x-basic.xml")
        svrl_body = (
            '<svrl:failed-assert test="false" id="OX-ERR" location="/order">'
            "<svrl:text>Order-X assertion without flag attribute</svrl:text>"
            "</svrl:failed-assert>"
        )
        with patch(
            "facturx.facturx.requests.post",
            return_value=_mock_saxon_response(svrl_body),
        ):
            with self.assertRaises(Exception) as ctx:
                xml_check_schematron(xml_bytes, flavor="order-x", level="basic")
        self.assertIn("Order-X assertion without flag attribute", str(ctx.exception))
