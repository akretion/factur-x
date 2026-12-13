# Copyright 2026 Akretion (https://www.akretion.com).
# @author Sébastien BEAU <sebastien.beau@akretion.com>

import os
import unittest

from facturx import (
    facturx_schematron_get_codedb_xml_file,
    get_flavor,
    get_level,
    get_xml_from_pdf,
    parse_ubl_cii_xml,
)
from lxml import etree

# from pprint import pprint

current_dir = os.path.dirname(os.path.abspath(__file__))


class TestAPI(unittest.TestCase):
    def test_extraction(self):
        path_file = os.path.join(current_dir, "fixtures/pdf/invoice_EN16931.pdf")
        with open(path_file, "rb") as pdf_file:
            get_xml_from_pdf(pdf_file, check_xsd=True, check_schematron=True)

    def test_get_flavor_and_get_level_and_parse(self):
        files2flavor_level = {
            "factur-x-minimum.xml": ("factur-x", "minimum"),
            "factur-x-basicwl.xml": ("factur-x", "basicwl"),
            "factur-x-basic.xml": ("factur-x", "basic"),
            "factur-x-en16931.xml": ("factur-x", "en16931"),
            "factur-x-extended.xml": ("factur-x", "extended"),
            "zugferd-basic.xml": ("zugferd", "basic"),
            "zugferd-comfort.xml": ("zugferd", "comfort"),
            "zugferd-extended.xml": ("zugferd", "extended"),
            "order-x-basic.xml": ("order-x", "basic"),
            "order-x-comfort.xml": ("order-x", "comfort"),
            "ubl-21-en16931.xml": ("ubl-2.1-invoice", "en16931"),
            "ubl-21-extended-ctc-fr.xml": ("ubl-2.1-invoice", "extended-ctc-fr"),
        }
        for filename, (flavor, level) in files2flavor_level.items():
            test_file_path = os.path.join(current_dir, f"fixtures/xml/{filename}")
            with open(test_file_path, "rb") as xml_file:
                xml_bytes = xml_file.read()
                xml_root = etree.fromstring(xml_bytes)
                flavor_detected = get_flavor(xml_root)
                self.assertEqual(flavor, flavor_detected)
                level_detected = get_level(xml_root, flavor=flavor)
                self.assertEqual(level, level_detected)
                if flavor in ("factur-x", "ubl-2.1-invoice"):
                    data_dict = parse_ubl_cii_xml(xml_root, flavor=flavor, level=level)
                    data_dict.pop("BT-24")

    def test_get_level_invalid_urn(self):
        # A CustomizationID without ":" (e-fff 1.0) must give the usual
        # ValueError, not an IndexError
        xml_root = etree.fromstring(
            b'<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2" '
            b'xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:'
            b'CommonBasicComponents-2">'
            b"<cbc:CustomizationID>1.0</cbc:CustomizationID></Invoice>"
        )
        with self.assertRaisesRegex(ValueError, "Invalid Factur-X/Order-X URN"):
            get_level(xml_root)

    def test_facturx_schematron_get_codedb_xml_file(self):
        for level in ("minimum", "basicwl", "basic", "en16931", "extended"):
            codedb_xml_bytes = facturx_schematron_get_codedb_xml_file(level)
            self.assertEqual(type(codedb_xml_bytes), bytes)
            etree.fromstring(codedb_xml_bytes)


class TestUblTaxRegistration(unittest.TestCase):
    def test_seller_tax_registration_any_non_vat_scheme(self):
        # BT-32 only needs a TaxScheme ID other than VAT (EN 16931).
        # XRechnung uses FC, Peppol examples use TAX.
        path = os.path.join(current_dir, "fixtures/xml/ubl-21-en16931.xml")
        with open(path, "rb") as f:
            xml_bytes = f.read()
        for scheme in ("LOC", "FC", "TAX"):
            with self.subTest(scheme=scheme):
                xml = xml_bytes.replace(
                    b"<cbc:ID>LOC</cbc:ID>", f"<cbc:ID>{scheme}</cbc:ID>".encode()
                )
                data = parse_ubl_cii_xml(xml, check_xsd=False)
                self.assertEqual(data["BG-4"]["tax_identifier"], "DGFIP_ref_1242")
                self.assertEqual(data["BG-4"]["vat_identifier"], "FR11999999998")
