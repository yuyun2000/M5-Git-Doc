"""Keep the versioned QMP6988 altitude guidance in older generated M5Unit-ENV pages."""

SOURCE = "https://github.com/m5stack/M5Unit-ENV/blob/e3384a7c3a109a078bfad2f244c3169f4dae466f"
HEADER = f"{SOURCE}/src/unit/unit_QMP6988.hpp#L205-L215"
IMPLEMENTATION = f"{SOURCE}/src/unit/unit_QMP6988.cpp#L563-L576"
MATH = f"{SOURCE}/src/utility/barometric_math.hpp#L19-L27"
VERSION = "https://github.com/m5stack/M5Unit-ENV/compare/1.6.0...1.7.0"

SUMMARY = (
    "M5Unit-ENV [1.7.0](" + VERSION + ") added three [UnitQMP6988 altitude methods](" + HEADER + "). "
    "They are also present in 1.7.4. On Unit ENV-III, use `unitENV3.qmp6988`. "
    "Pass sea-level pressure in pascals to `altitude(sea_level_pa)` for an estimate in metres. "
    "At a known location, call `setAltitudeReference()` once with a valid pressure sample, "
    "then add `relativeAltitude()` to the known height in metres."
)

GUIDE = f"""## QMP6988 altitude and known-height reference

{SUMMARY}

| Method | Meaning |
| --- | --- |
| `float altitude(float sea_level_pa = 101325.0f) const` | Estimate altitude in metres using the supplied sea-level pressure (QNH). Multiply hPa by 100 to obtain Pa. |
| `void setAltitudeReference()` | Save the current buffered pressure as the zero point for relative measurements. This takes no height argument. |
| `float relativeAltitude() const` | Return the height change in metres from the saved pressure. The initial reference is 101325 Pa. Setting this reference does not change `altitude()`. |

Use periodic pressure measurements. `pressure()` reads the oldest buffered sample and returns `NaN` if the buffer is empty. The default buffer holds one sample. With a larger buffer, consume older readings before setting a new reference. Avoid temperature-only mode for this workflow.

The helper below assumes that the first valid pressure sample is taken at 250 m. Include it after the unit header. Keep a separate `bool anchored = false;` for each sensor outside the loop, and call `anchoredHeight(unitENV3.qmp6988, anchored)` after each pressure update. Set `anchored` back to `false` only when re-establishing the reference at the known location.

```cpp
#include <cmath>

float anchoredHeight(m5::unit::UnitQMP6988& qmp, bool& anchored)
{{
    const float pressurePa = qmp.pressure();
    if (!std::isfinite(pressurePa) || pressurePa <= 0.0f) {{
        return NAN;
    }}
    if (!anchored) {{
        qmp.setAltitudeReference();
        anchored = true;
    }}
    return 250.0f + qmp.relativeAltitude();
}}
```

For a sea-level pressure estimate from a known height `h` and a simultaneous pressure `p`, use `p / std::pow(1.0f - h / 44330.0f, 5.255f)`. Save this value in Pa and pass it to `altitude()` on later readings. This inverts the [library formula]({MATH}). It can give a slightly different result from adding a local height change to a known elevation. Weather changes can affect both estimates.

[Reference and altitude implementation in 1.7.4]({IMPLEMENTATION})"""

# Apply the supplement only to known snapshots that lack the newer methods.
_TARGETS = {
    "QMP6988 (Barometric Pressure)": ("## Class Architecture", GUIDE),
    "ENV3 (ENVIII - Composite Unit)": ("## Component Access Patterns", SUMMARY),
    "API Reference": ("### QMP6988/BMP280 - Use Case Presets", "### QMP6988 altitude\n\n" + SUMMARY),
}


def add_altitude_guide(page_name, body):
    target = _TARGETS.get(page_name)
    if not target or "setAltitudeReference" in body:
        return body
    anchor, text = target
    if body.count("\n" + anchor + "\n") != 1:
        return body
    before, after = body.split("\n" + anchor + "\n")
    if page_name == "ENV3 (ENVIII - Composite Unit)":
        body = f"{before}\n{anchor}\n\n{text}\n{after}"
    else:
        body = f"{before}\n{text}\n\n{anchor}\n{after}"
    if page_name == "QMP6988 (Barometric Pressure)":
        body = body.replace(
            "## Purpose and Scope\n\n",
            "## Purpose and Scope\n\n"
            "On Unit ENV-III and Unit Mini BPS v1.1, `UnitQMP6988` provides `altitude(sea_level_pa)`, "
            "`setAltitudeReference()` and `relativeAltitude()` starting with M5Unit-ENV 1.7.0. "
            "The original Unit Mini BPS uses a BMP280. See [supported units]("
            + SOURCE + "/README.md#L29-L32).\n\n",
            1,
        )
    return body.replace(
        "- `temperature()`, `pressure()` - Access latest buffered measurements",
        "- `temperature()`, `pressure()` - Access the oldest buffered measurements",
    )
