"""SBML Level 3 rate rules for the research model's three amount states."""
from dataclasses import asdict
from xml.etree import ElementTree as ET

SBML = "http://www.sbml.org/sbml/level3/version2/core"
MATH = "http://www.w3.org/1998/Math/MathML"


def write_sbml(path, parameters):
    def node(parent, tag, **attrs):
        return ET.SubElement(parent, tag, attrs)

    def math(op, *children):
        if not children:
            item = ET.Element("ci")
            item.text = op
            return item
        item = ET.Element("apply")
        node(item, op)
        item.extend(children)
        return item

    root = ET.Element("sbml", xmlns=SBML, level="3", version="2")
    model = node(root, "model", id="illustrative_pk")
    compartments = node(model, "listOfCompartments")
    for name, volume in (("gut", 1), ("central", parameters.volume_l), ("peripheral", parameters.peripheral_l)):
        node(compartments, "compartment", id=name, constant="true", size=str(volume), spatialDimensions="3")
    species = node(model, "listOfSpecies")
    amount = parameters.bioavailability * parameters.dose_mg
    for compartment in ("gut", "central", "peripheral"):
        initial = amount if compartment == "gut" and not parameters.infusion_h else 0
        node(species, "species", id="a_"+compartment, compartment=compartment,
             initialAmount=str(initial), hasOnlySubstanceUnits="true", boundaryCondition="false", constant="false")
    params = node(model, "listOfParameters")
    for name, value in asdict(parameters).items():
        node(params, "parameter", id=name, value=str(value), constant="true")

    c = math("divide", math("a_central"), math("volume_l"))
    absorbed = math("times", math("absorption_h"), math("a_gut"))
    exchange = math("times", math("exchange_l_h"), math("minus", c,
                    math("divide", math("a_peripheral"), math("peripheral_l"))))
    eliminated = math("plus", math("times", math("clearance_l_h"), c),
                      math("divide", math("times", math("vmax_mg_h"), c), math("plus", math("km_mg_l"), c)))
    gain = absorbed
    if parameters.infusion_h:
        time = ET.Element("csymbol", encoding="text", definitionURL="http://www.sbml.org/sbml/symbols/time")
        time.text = "time"
        piecewise = ET.Element("piecewise")
        piece = node(piecewise, "piece")
        piece.extend([math("divide", math("times", math("dose_mg"), math("bioavailability")), math("infusion_h")),
                      math("lt", time, math("infusion_h"))])
        node(node(piecewise, "otherwise"), "cn").text = "0"
        gain = math("plus", absorbed, piecewise)
    rules = node(model, "listOfRules")
    for name, equation in (("gut", math("minus", absorbed)), ("central", math("minus", gain, math("plus", exchange, eliminated))),
                           ("peripheral", exchange)):
        rule = node(rules, "rateRule", variable="a_"+name)
        node(rule, "math", xmlns=MATH).append(equation)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
