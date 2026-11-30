import unittest

from lxml import etree

from facturx.facturx import generate_xmp_bytes

RDF_NS = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
PDF_METADATA = {"title": "Title", "author": "Author", "subject": "Subject"}


def _xmpmeta(flavor, level):
    xmp_bytes = generate_xmp_bytes(flavor, level, None, PDF_METADATA)
    start = xmp_bytes.index(b"<x:xmpmeta")
    end = xmp_bytes.rindex(b"</x:xmpmeta>") + len(b"</x:xmpmeta>")
    return xmp_bytes, etree.fromstring(xmp_bytes[start:end])


class TestXmp(unittest.TestCase):
    """XMP packet must be parsable by Adobe XMPCore (used by veraPDF)"""

    def test_every_rdf_description_has_rdf_about(self):
        for flavor, level in (("factur-x", "en16931"), ("factur-x", "minimum")):
            _xmp_bytes, root = _xmpmeta(flavor, level)
            descriptions = list(root.iter(f"{{{RDF_NS}}}Description"))
            self.assertTrue(descriptions)
            for description in descriptions:
                self.assertEqual(description.get(f"{{{RDF_NS}}}about"), "")

    def test_rdf_rdf_declares_the_rdf_namespace(self):
        xmp_bytes, root = _xmpmeta("factur-x", "en16931")
        rdf_rdf = root.find(f"{{{RDF_NS}}}RDF")
        self.assertIsNotNone(rdf_rdf)
        self.assertEqual(set(root.nsmap), {"x"})
        self.assertIn(f'<rdf:RDF xmlns:rdf="{RDF_NS}"'.encode(), xmp_bytes)

    def test_pdfa_identification_is_present(self):
        xmp_bytes, _root = _xmpmeta("factur-x", "en16931")
        self.assertIn(b"<pdfaid:part>3</pdfaid:part>", xmp_bytes)
        self.assertIn(b"<pdfaid:conformance>B</pdfaid:conformance>", xmp_bytes)
