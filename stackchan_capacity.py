"""Keep the StackChan body rating in generated pages aligned with M5Stack.

Sources:
https://docs.m5stack.com/en/StackChan
https://docs.m5stack.com/en/base/StackChan_Body
https://github.com/m5stack/StackChan/blob/0ba4c6ba3aa3d910c2240466132fadfcd0b8a7f5/README.md#L15
"""

import re

# Match the known body descriptions only. A different accessory or a current
# expressed in mA may legitimately have a different rating.
_BODY_PHRASES = {
    "Actuators and Output Devices": (
        "The robot body includes a **700 mAh battery**",
        'Battery["700mAh Battery<br/>Robot Body"]',
    ),
    "Communication Interfaces": ("to charge internal 700 mAh battery",),
    "CoreS3 Controller": ("| **700 mAh battery** | Power rails |",),
    "Hardware & Robot": (
        "**Power**: USB-C interface and 700 mAh battery",
        'Battery["700mAh Battery"]',
        'Battery["700mAh Battery<br/>Li-ion"]',
        "**Power**: Charges the 700 mAh battery",
    ),
    "Overview": ("**Power:** USB-C interface, 700 mAh battery",),
    "Power and Safety": (
        'Battery["700 mAh Battery<br/>Internal Storage"]',
        "| Internal Battery | 700 mAh capacity |",
        'BATT["Battery<br/>700mAh"]',
    ),
    "System Architecture": ('Battery["700mAh Battery"]',),
}

# Replacing only the capacity in this table would present the same runtime
# estimates as measurements of a different cell. The sources give no runtimes.
_RUNTIME_TABLE = re.compile(
    r"^\| Operating Mode \| Typical Current \| Battery Life \(700mAh\) \|\n"
    r"(?:\|[^\n]+\|\n)+\nSources: \[README\.md:11-15\]\(\)$",
    re.MULTILINE,
)
_CAPACITY = (
    "The [StackChan robot body](https://docs.m5stack.com/en/base/StackChan_Body) "
    "has a 550 mAh battery. The [K151 and K151-R specifications]"
    "(https://docs.m5stack.com/en/StackChan) give the battery capacity. "
    "Runtime depends on servo activity, display use and wireless traffic."
)


def correct_stackchan_capacity(page_name, body):
    """Apply the known corrections without rewriting unrelated battery data."""
    for phrase in _BODY_PHRASES.get(page_name, ()):
        body = body.replace(phrase, phrase.replace("700", "550"))
    if page_name == "Power and Safety":
        body = body.replace(
            "The 700 mAh internal battery enables portable operation of the StackChan robot.",
            _CAPACITY,
        ).replace(
            'Cell["Lithium Battery Cell<br/>700 mAh Capacity<br/>3.7V Nominal"]',
            'Cell["Robot body battery<br/>550 mAh Capacity"]',
        )
    if page_name == "Factory Firmware Features":
        body = _RUNTIME_TABLE.sub(_CAPACITY, body)
    return body
