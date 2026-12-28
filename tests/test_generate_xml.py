# Copyright 2026 Akretion France (https://www.akretion.com).
# @author: Alexis de Lattre <alexis.delattre@akretion.com>

import datetime
import json
import unittest

# from pprint import pprint
# from deepdiff import DeepDiff
from facturx import (
    data_dict_to_json,
    generate_xml,
    is_credit_note,
    parse_ubl_cii_xml,
)

FLAVOR2LEVELS = {
    "factur-x": ["extended", "en16931", "basicwl", "extended-ctc-fr"],
    "ubl-2.1": ["en16931", "extended-ctc-fr"],
}


class TestGenerateXML(unittest.TestCase):
    def _prepare_data_dict(self):
        data_dict = {
            "BT-1": "F124212",
            "BT-2": datetime.date(2026, 6, 17),
            "BT-3": "380",
            "BT-5": "USD",
            "BT-6": "EUR",
            # for BT-8, as the values are different in UBL and CII
            # we use a codification: 'invoice', 'delivery' or 'payment'
            "BT-8": "invoice",
            "BT-9": datetime.date(2026, 7, 16),
            "BT-10": "120943",
            "BT-11": "Projet_Zorro",
            "BT-11-0": "Zorro super projet",
            "BT-12": "Contrat_du_siècle",
            "EXT-FR-FE-01": "GC",
            "EXT-FR-FE-199": datetime.date(2020, 2, 12),  # contract date
            "BT-13": "PO1242",
            "EXT-FR-FE-197": datetime.date(2026, 5, 31),  # PO date
            "BT-14": "DEVIS2093",
            "BT-15": "BR-2026/06/42",
            "BT-16": "BL-2026/05/12",
            "EXT-FR-FE-198": datetime.date(2026, 6, 12),  # BL date
            "BT-19": "401HOF",
            "BT-20": "30 jours net",
            "BT-23": "S1",
            "BG-4": {  # Seller
                "name": "Au bon moulin",
                "biz_name": "L'huile d'olive en folie",
                "identifiers": {
                    # key = schemeID, value = GlobalID value
                    # if not key: value = ID
                    # None: 'REF_SELLER',  # not allowed by UBL schematron
                    "0009": "99999999800019",
                    "0224": "Code_ROUTAGE_seller",
                },
                "legal_identifier": "999999998",
                "legal_identifier_schemeid": "0002",
                "legal_info": "SARL au capital de 42 000 € - APE 6201Z",
                "vat_identifier": "FR11999999998",
                "tax_identifier": "DGFIP_ref_1242",
                "einvoicing_addr": "999999998_042",
                "einvoicing_addr_schemeid": "0225",
                "addr_l1": "1242 chemin de l'olive",
                "addr_l2": "Lieu dit des senteurs",
                "addr_l3": "ZAC du Mont Ventoux",
                "city": "Malaucène",
                "postcode": "84340",
                "country_subdivision": "Vaucluse",
                "country_code": "FR",
                "contacts": [
                    {
                        "name": "M. Rémi Dupont",
                        "phone": "+33 6 12 42 12 42",
                        "email": "commercial@aubonmoulin.com",
                    }
                ],
            },
            "BG-7": {  # Buyer
                "name": "Ma jolie boutique SARL",
                "biz_name": "Ma jolie Trading Brand",
                "identifiers": {
                    # for buyer: either ID (key None) or GlobalID, not both
                    #                None: "REF_BUYER",
                    "0009": "78787878400018",
                    # FX schematron doesn't allow multiple schemes for buyer
                    # but it allows that for seller... I don't understand this !
                    #                "0224": 'code_routage_buyer',
                },
                "legal_identifier": "787878784",
                "legal_identifier_schemeid": "0002",
                "vat_identifier": "FR19787878784",
                "einvoicing_addr": "787878784",
                "einvoicing_addr_schemeid": "0225",
                "addr_l1": "35 rue de la République",
                "addr_l2": "La presqu'île",
                "city": "Lyon",
                "postcode": "69001",
                "country_subdivision": "Rhône",
                "country_code": "FR",
                # either personName (BT-56) OR DepartmentName (BT-56-0), not both
                "contacts": [
                    {
                        "name": "Mme Laëtitia Durand",
                        "phone": "+33 7 42 12 42 12",
                        "email": "laetita.durand@jolieboutique.com",
                    }
                ],
            },
            "EXT-FR-FE-BG-03": {  # Seller Agent
                "name": "M. Rémi Agent",
                "contacts": [
                    {
                        "name": "Rémi Agent",
                        "phone": "+33 7 87 32 34 54",
                        "email": "remi@superagent.com",
                    }
                ],
            },
            "EXT-FR-FE-BG-01": {  # Buyer Agent
                "name": "M. Négociateur CHEF",
                "contacts": [
                    {
                        "name": "Charlotte Dupont",
                        "phone": "+33 7 88 55 33 22",
                        "email": "charlotte@supernegociatrice.eu",
                    }
                ],
            },
            "EXT-FR-FE-BG-05": {  # Invoicer
                "name": "Facturier SARL",
                "country_code": "FR",
                "postcode": "97400",
                "city": "St Denis",
                "addr_l1": "12 rue Sainte Marie",
                "legal_identifier": "704721240",
                "legal_identifier_schemeid": "0002",
            },
            "EXT-FR-FE-BG-04": {  # Invoicee
                "name": "Receipee EURL",
                "country_code": "FR",
                "postcode": "69001",
                "city": "Lyon",
                "addr_l1": "42 boulevard de la Croix Rousse",
                "legal_identifier": "528010523",
                "legal_identifier_schemeid": "0002",
            },
            "BG-10": {  # Tax Representative
                "name": "Facto BNP",
                "legal_identifier": "123321123",
                "legal_identifier_schemeid": "0002",
            },
            "BG-11": {  # Tax Representative
                "name": "Société écran",
                "country_code": "FR",
                "vat_identifier": "FR15123456789",
                "postcode": "74210",
                "city": "Seythenex",
                "addr_l1": "1242 route des Caillets",
            },
            "BT-73": datetime.date(2026, 6, 1),
            "BT-74": datetime.date(2026, 6, 30),
            # Incoterms EXT-FR-FE-BG-14
            "EXT-FR-FE-185": "EXW",
            "EXT-FR-FE-186": "Lunel-Viel",
            # Start Ship to
            "BG-13": {
                "name": "Plateforme logistique FastIT",
                "identifiers": {
                    "0009": "63636363200010",
                },
                "country_code": "FR",
                "city": "Carpentras",
                "postcode": "84200",
                "addr_l1": "5 avenue Georges Clémenceau",
                "addr_l2": "ZAC du lac vert",
            },
            "BT-72": datetime.date(2026, 6, 14),
            "BT-81": "30",
            "BT-82": "Virement",
            "BT-83": "Avis de paiement",
            #            "BT-87": "567890",
            #            "BT-88": "Alexis de Lattre",
            "BT-84": "FR2012421242124212421242124",
            "BT-85": "Au bon moulin SARL",
            "BT-86": "QNTOFRP1XXX",
            "BT-89": "RUM_9083209",
            # Payeur EXT-FR-FE-BG-02
            "EXT-FR-FE-BG-02": {
                "name": "Société payeur",
                "country_code": "FR",
                "postcode": "05100",
                "city": "Névache",
                "addr_l1": "Vallée étroite",
                "einvoicing_addr": "754760932",
                "einvoicing_addr_schemeid": "0225",
                "legal_identifier": "754760932",
                "legal_identifier_schemeid": "0002",
            },
            "BT-91": "FR7312345678901275089715A98",
            "BT-90": "FR09ZZZ124299",
            "BG-1": [
                {
                    "BT-21": "AAI",
                    "BT-22": "Ceci est une information générale",
                },
                {
                    "BT-21": "ADN",
                    "BT-22": "B2G",
                },
                {"BT-22": "note sans sujet !"},
                {
                    "BT-21": "PMT",
                    "BT-22": "Indemnité forfaitaire pour frais de recouvrement "
                    "en cas de retard de paiement : 40 €.",
                },
                {
                    "BT-21": "PMD",
                    "BT-22": "Tout retard de paiement engendre une pénalité "
                    "exigible à compter de la date d'échéance, "
                    "calculée sur la base de trois fois le taux d'intérêt légal.",
                },
                {
                    "BT-21": "AAB",
                    "BT-22": "Les réglements reçus avant la date d'échéance "
                    "ne donneront pas lieu à escompte.",
                },
            ],
            "BG-23": [
                {
                    "BT-117": "27.6",
                    "BT-116": "138.00",
                    "BT-118": "S",
                    "BT-119": "20.00",
                },
                {
                    "BT-117": "7.43",
                    "BT-116": "135.00",
                    "BT-118": "S",
                    "BT-119": "5.50",
                },
            ],
            "BT-106": "273.00",
            "BT-107": "5.50",
            "BT-108": "5.50",
            "BT-109": "273.00",
            "BT-110": "35.03",  # in BT-5
            "BT-111": "30.47",  # in BT-6  (rate 1.15)
            "BT-112": "308.03",
            "BT-113": "100.00",
            "BT-115": "208.03",
            "BG-3": [
                {
                    "BT-25": "F124211",
                    "EXT-FR-FE-02": "386",
                    "BT-26": datetime.date(2025, 12, 30),
                },
                {
                    "BT-25": "F124210",
                    #     'BT-26': datetime.date(2025, 9, 1),
                },
            ],
            "BT-17": ["LOT12", "LOT13"],
            "BT-18": {  # key = BT-18-1: value = BT-18
                "AHK": "EMPL042",
                "AAG": "PROPAL_8890",
            },
            "BG-24": [
                # Only one BT-123 is allowed per BG-24 block
                {
                    "BT-122": "JUSTIF42",
                    # "BT-123": "DOCUMENT_ANNEXE",  # allowed codes in BR-FR-17
                    "BT-124": "https://www.share.com/justif42.pdf",
                },
                {
                    "BT-122": "JUSTIF43",
                    "BT-123": "BON_LIVRAISON",
                    "BT-125": b"code;date;product;qty;uom",
                    "BT-125-1": "text/csv",
                    "BT-125-2": "BL1242.csv",
                },
            ],
            "BG-20": [
                {
                    "amount": "3.00",
                    "base_amount": "138.00",
                    "reason": "Consigne",
                    "vat_category_code": "S",
                    "vat_rate": "20.00",
                },
                {
                    "amount": "2.50",
                    "base_amount": "138.00",
                    "reason": "Réduc fidélité",
                    "vat_category_code": "S",
                    "vat_rate": "20.00",
                },
            ],
            "BG-21": [
                {
                    "amount": "2.50",
                    "base_amount": "138.00",
                    "reason": "Surtaxe carburant",
                    "vat_category_code": "S",
                    "vat_rate": "20.00",
                },
                {
                    "amount": "1.00",
                    "vat_category_code": "S",
                    "vat_rate": "20.00",
                    "reason": "test BT177",
                    "reason_code": "ADJ",
                },
                {
                    "amount": "2.00",
                    "vat_category_code": "S",
                    "vat_rate": "20.00",
                    "reason": "test BT177 non VAT Tax",
                    "non_vat_tax_code": "OTH",
                },
            ],
            "BG-25": [  # Invoice lines
                {
                    "BT-126": "1",
                    "BT-127-00": [
                        {
                            "EXT-FR-FE-183": "AAA",
                            "BT-127": "Olives récoltées exclusivement dans le "
                            "Vaucluse (FR) et pressées au moulin des moines.",
                        },
                        {"EXT-FR-FE-183": "BAO", "BT-127": "Test d'acidité : 7,5."},
                    ],
                    "BT-155": "JOIO50CL",
                    "BT-153": "Huile d'olive Joio 50cl",
                    "BT-157": "3518370900150",
                    "BT-157-1": "0160",
                    "BT-159": "FR",
                    "BT-146": "13.50",
                    "BT-147-00": [
                        {
                            "BT-147": "1.50",
                            "EXT-FR-FE-195": "Négocié spécialement pour cette commande",
                            "EXT-FR-FE-196": "103",
                        }
                    ],
                    "BT-148": "15.00",
                    "BT-149": "1",
                    "BT-129": "10",
                    "BT-128": {  # key = BT-128-1: value = BT-128
                        "MWB": "XYZ78932",
                    },
                    "BT-130": "C62",
                    "BT-133": "623400",
                    "BT-151": "S",
                    "BT-152": "5.50",
                    "BT-131": "135.00",  # Total HT
                    "BT-132": "PO1242-L1",
                    "BT-134": datetime.date(2026, 6, 14),
                    "BT-135": datetime.date(2026, 6, 15),
                    "EXT-FR-FE-BG-12": {  # Seller at line level
                        "name": "Market Quality Place",
                        "biz_name": "Market No Place",
                        "identifiers": {
                            "0009": "68822825300011",
                        },
                        "legal_identifier": "688228253",
                        "legal_identifier_schemeid": "0002",
                        "vat_identifier": "FR01688228253",
                        # tax_identifier is disabled because the
                        # Factur-X extended schematron has a bug, cf
                        # https://github.com/fnfempe/France_RFE/issues/85
                        # "tax_identifier": "DGFIP_ref_87932",
                        "einvoicing_addr": "688228253_SUFFIX",
                        "einvoicing_addr_schemeid": "0225",
                        "addr_l1": "7 rue du Pic d'Assan",
                        "addr_l2": "L'Ochette",
                        "addr_l3": "ZAC du Mystère",
                        "city": "Ceillac",
                        "postcode": "05600",
                        "country_subdivision": "Hautes-Alpes",
                        "country_code": "FR",
                    },
                    "EXT-FR-FE-144": "Order-678",
                    "EXT-FR-FE-145": "OrderLine-490",
                    "EXT-FR-FE-135": "PX9021",
                    # ref to previous invoice
                    "EXT-FR-FE-136": "F824739",
                    "EXT-FR-FE-139": "12",
                    "EXT-FR-FE-137": "380",
                    "EXT-FR-FE-138": datetime.date(2025, 12, 24),
                    "EXT-FR-FE-163": "DETAIL",
                    "EXT-FR-FE-181": "7.43",
                    "EXT-FR-FE-182": "6.46",
                    "EXT-FR-FE-184": "142.43",
                    "EXT-FR-FE-193": "DAP",
                    "EXT-FR-FE-194": "Barcelona",
                    "EXT-FR-FE-200": datetime.date(2026, 2, 21),
                    "BG-32": [  # key = BT-160: value = BT-161
                        {
                            "BT-160": "Couleur",
                            "BT-161": "Vert",
                        },
                        {
                            "EXT-FR-FE-159": "SIZE_CODE",
                            # "BT-160": "Taille",
                            # "BT-161": "L",
                            "EXT-FR-FE-160": "80.5",
                            "EXT-FR-FE-161": "CMT",
                        },
                    ],
                    "BT-158": {  # key = BT-158-1, value = {BT-158-2: BT-158}
                        "BB": {
                            "1.0": "LOT1242",
                            "1.1": "LOTAZER",
                            None: "LOTnoVERSION",
                        },
                        "HS": {"2.0": "150920"},
                        "TSP": {None: "15092090"},  # NC8
                    },
                    "BG-27": [
                        {
                            "amount": "1.50",
                            "base_amount": "135.00",
                            "reason": "test",
                            "reason_code": "95",
                        },
                    ],
                    "BG-28": [
                        {
                            "amount": "1.50",
                            "base_amount": "15.00",
                            "rate": "10.00",
                            "reason": "test inverse",
                            "reason_code": "ABL",
                        },
                    ],
                },
                {
                    "BT-126": "2",
                    "BT-127-00": [
                        {
                            "EXT-FR-FE-183": "AAA",
                            "BT-127": "Nougat préparé par les moines et les "
                            "moniales du Barroux (FR)",
                        }
                    ],
                    "BT-155": "NOUGATCUBES",
                    "BT-156": "KUB_NOUGAT",
                    "BT-153": "Nougats en cubes",
                    "BT-154": "Nougat de Provence découpés en petits cubes de la "
                    "taille d'un bonbon",
                    "BT-157": "3518370400049",
                    "BT-157-1": "0160",
                    "BT-159": "FR",
                    "BT-146": "6.90",
                    "BT-147-00": [
                        {
                            "BT-147": "1.05",
                            "EXT-FR-FE-195": "Comme indiqué dans le contrat",
                            "EXT-FR-FE-196": "104",
                        }
                    ],
                    "BT-148": "7.95",
                    "BT-149": "1",
                    "BT-128": {  # key = BT-128-1: value = BT-128
                        "MWB": "AWB129871",
                    },
                    "BT-129": "20",
                    "BT-130": "C62",
                    "BT-133": "623400",
                    "BT-151": "S",
                    "BT-152": "20.00",
                    "BT-131": "138.00",  # Total HT
                    "BT-132": "PO1242-L2",
                    "EXT-FR-FE-135": "PO982749",
                    "EXT-FR-FE-140": "BL0982432",
                    "EXT-FR-FE-141": "AVIS9074398",
                    "EXT-FR-FE-BG-10": {
                        "name": "Alpes du Sud Logistique",
                        "postcode": "05600",
                        "addr_l1": "12 rue de Vanban",
                        "city": "Eygliers",
                        "country_code": "FR",
                    },
                    # ref to previous invoice
                    "EXT-FR-FE-136": "F824739",
                    "EXT-FR-FE-139": "12",
                    "EXT-FR-FE-137": "380",
                    "EXT-FR-FE-138": datetime.date(2025, 12, 24),
                    "EXT-FR-FE-158": datetime.date(2026, 6, 16),
                    "EXT-FR-FE-163": "DETAIL",
                    "EXT-FR-FE-181": "27.60",
                    "EXT-FR-FE-182": "24.0",
                    "EXT-FR-FE-184": "165.6",
                },
            ],
        }
        return data_dict

    def _check_data_in_xml(self, data_dict, xml_str, flavor="factur-x"):
        if isinstance(data_dict, dict):
            for key, value in data_dict.items():
                if isinstance(value, str):
                    if (
                        isinstance(key, str)
                        and not key.endswith("-0")
                        and key != "BT-8"
                    ):
                        self.assertIn(value, xml_str)
                elif isinstance(value, datetime.date):
                    if flavor == "factur-x":
                        value_str = value.strftime("%Y%m%d")
                    elif flavor == "ubl-2.1":
                        value_str = value.strftime("%Y-%m-%d")
                    self.assertIn(value_str, xml_str)
                else:
                    self._check_data_in_xml(data_dict[key], xml_str, flavor=flavor)
        elif isinstance(data_dict, list):
            for item in data_dict:
                self._check_data_in_xml(item, xml_str, flavor=flavor)

    def test_generate_and_parse_xml(self):
        # I need to re-generate data_dict before every call to generate_cii_xml()
        # because generate_xml modifies data_dict
        for flavor in ("factur-x", "ubl-2.1"):
            for level in FLAVOR2LEVELS[flavor]:
                for bt3 in ("380", "381"):
                    print(f"flavor={flavor} level={level} BT-3={bt3}")
                    data_dict = self._prepare_data_dict()
                    data_dict["BT-3"] = bt3
                    xml_bytes = generate_xml(
                        data_dict,
                        flavor=flavor,
                        level=level,
                        check_schematron="fr-ctc",
                        prefixed_namespaces=True,
                    )
                    xml_str = xml_bytes.decode("utf-8")
                    # pprint(data_dict)
                    # pprint(xml_str)
                    self._check_data_in_xml(data_dict, xml_str, flavor=flavor)
                    parsed_data_dict = parse_ubl_cii_xml(xml_bytes, check_xsd=False)
                    # pprint(parsed_data_dict)
                    if parsed_data_dict != data_dict:
                        # diff = DeepDiff(data_dict, parsed_data_dict)
                        # pprint(diff)
                        self.assertFalse(
                            "Parsed parsed_data_dict is different than data_dict"
                        )

    def test_generate_and_parse_xml_json(self):
        # I need to re-generate data_dict before every call to generate_cii_xml()
        # because generate_xml modifies data_dict
        for flavor in ("factur-x", "ubl-2.1"):
            for level in FLAVOR2LEVELS[flavor]:
                for bt3 in ("380", "381"):
                    print(f"JSON test: flavor={flavor} level={level} BT-3={bt3}")
                    data_dict = self._prepare_data_dict()
                    data_dict["BT-3"] = bt3
                    if bt3 == "381":
                        self.assertTrue(is_credit_note(data_dict))
                    else:
                        self.assertFalse(is_credit_note(data_dict))
                    json_str = data_dict_to_json(data_dict)
                    data_dict_from_json = json.loads(json_str)
                    xml_bytes = generate_xml(
                        data_dict_from_json,
                        flavor=flavor,
                        level=level,
                        check_schematron="fr-ctc",
                        prefixed_namespaces=True,
                    )
                    # xml_str = xml_bytes.decode("utf-8")
                    # pprint(xml_str)
                    parsed_data_dict = parse_ubl_cii_xml(
                        xml_bytes,
                        check_xsd=False,
                        float_as="string",
                    )
                    # pprint(parsed_data_dict)
                    if data_dict_from_json != parsed_data_dict:
                        # diff = DeepDiff(data_dict_from_json, parsed_data_dict)
                        # pprint(diff)
                        self.assertFalse(
                            "Parsed parsed_json_str is different than json_str"
                        )
                    parsed_json_str = data_dict_to_json(parsed_data_dict)
                    self.assertTrue(isinstance(parsed_json_str, str))

    def test_ubl_notes_starting_with_hash(self):
        for bt3 in ("380", "381"):
            data_dict = self._prepare_data_dict()
            data_dict["BT-3"] = bt3
            data_dict["BG-1"] = [
                {"BT-22": "#PO-12345"},
                {"BT-21": "AAI", "BT-22": "Order confirmed"},
            ]
            data_dict["BG-25"][0]["BT-127-00"] = [
                {"BT-127": "#12345"},
                {"EXT-FR-FE-183": "AAA", "BT-127": "Batch number"},
            ]
            xml_bytes = generate_xml(
                data_dict,
                flavor="ubl-2.1",
                level="extended-ctc-fr",
                check_schematron=False,
            )
            parsed = parse_ubl_cii_xml(xml_bytes)
            with self.subTest(bt3=bt3, notes="header"):
                self.assertEqual(parsed["BG-1"], data_dict["BG-1"])
            with self.subTest(bt3=bt3, notes="line"):
                self.assertEqual(
                    parsed["BG-25"][0]["BT-127-00"],
                    data_dict["BG-25"][0]["BT-127-00"],
                )

    def test_generate_xml_qty_float(self):
        for qty, qty_str in (
            (10080000.0, "10080000"),
            (123456.7, "123456.7"),
            (10.0, "10"),
            (0.25, "0.25"),
        ):
            for flavor in ("factur-x", "ubl-2.1"):
                data_dict = self._prepare_data_dict()
                data_dict["BG-25"][0]["BT-129"] = qty
                xml_bytes = generate_xml(
                    data_dict,
                    flavor=flavor,
                    level="en16931",
                    check_schematron=False,
                )
                self.assertIn(f'unitCode="C62">{qty_str}<', xml_bytes.decode("utf-8"))

    def test_sales_order_reference_without_purchase_order_reference(self):
        # BT-14 without BT-13: in UBL, cbc:ID is mandatory in cac:OrderReference
        # so "NA" is used as BT-13 (Peppol BIS 3)
        for flavor in ("factur-x", "ubl-2.1"):
            for level in FLAVOR2LEVELS[flavor]:
                if level == "basicwl":  # BT-14 is not available in basicwl
                    continue
                data_dict = self._prepare_data_dict()
                data_dict.pop("BT-13")
                data_dict.pop("EXT-FR-FE-197")
                xml_bytes = generate_xml(
                    data_dict,
                    flavor=flavor,
                    level=level,
                    check_schematron="fr-ctc",
                    prefixed_namespaces=True,
                )
                xml_str = xml_bytes.decode("utf-8")
                self.assertIn("DEVIS2093", xml_str)
                if flavor == "ubl-2.1":
                    self.assertIn(
                        "<cac:OrderReference><cbc:ID>NA</cbc:ID>"
                        "<cbc:SalesOrderID>DEVIS2093</cbc:SalesOrderID>",
                        "".join(xml_str.split()),
                    )
                parsed_data_dict = parse_ubl_cii_xml(xml_bytes, check_xsd=False)
                self.assertNotIn("BT-13", parsed_data_dict)
                self.assertEqual(parsed_data_dict["BT-14"], "DEVIS2093")
                self.assertEqual(parsed_data_dict, data_dict)

    def test_parse_ubl_purchase_order_reference_na(self):
        data_dict = self._prepare_data_dict()
        data_dict["BT-13"] = "NA"
        data_dict.pop("EXT-FR-FE-197")
        xml_bytes = generate_xml(data_dict, flavor="ubl-2.1", level="en16931")
        parsed_data_dict = parse_ubl_cii_xml(xml_bytes, check_xsd=False)
        self.assertNotIn("BT-13", parsed_data_dict)
        self.assertEqual(parsed_data_dict["BT-14"], "DEVIS2093")
        # "NA" without BT-14 is not the Peppol convention: keep it as is
        data_dict = self._prepare_data_dict()
        data_dict["BT-13"] = "NA"
        data_dict.pop("BT-14")
        xml_bytes = generate_xml(data_dict, flavor="ubl-2.1", level="en16931")
        parsed_data_dict = parse_ubl_cii_xml(xml_bytes, check_xsd=False)
        self.assertEqual(parsed_data_dict["BT-13"], "NA")

    def test_generate_xml_level_autodetect(self):
        # test common formats
        for bt24 in (
            "urn:cen.eu:en16931:2017",
            "urn:cen.eu:en16931:2017#conformant#urn.cpro.gouv.fr:1p0:extended-ctc-fr",
        ):
            for flavor in ("factur-x", "ubl-2.1"):
                print(f"autodetect test: flavor={flavor} BT-24={bt24}")
                data_dict = self._prepare_data_dict()
                data_dict["BT-24"] = bt24
                generate_xml(data_dict, flavor=flavor)  # autodetect
        with self.assertRaises(ValueError):
            data_dict = self._prepare_data_dict()
            data_dict["BT-24"] = "urn:factur-x.eu:1p0:basicwl"
            generate_xml(data_dict, flavor="ubl-2.1")
