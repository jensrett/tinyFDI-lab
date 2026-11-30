
#!/usr/bin/env python3

"""Prepare and validate the Three-Tank benchmark."""

import argparse
import csv
import ctypes
import math
import os
import subprocess
import tempfile

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

DATASETS_DIR = ROOT / "datasets"
RESULTS_DIR = ROOT / "results"
INCLUDE_DIR = ROOT / "include"
SOURCE_DIR = ROOT / "src"

N_SAMPLES = 1000
SAMPLING_TIME = 0.02

Q_FRAC = 20
Q_SCALE = 1 << Q_FRAC

CAUSALITIES = ["int", "diff"]
NUMERICAL_TYPES = ["f64", "f32", "q20"]

CTYPES = {
    "f64": ctypes.c_double,
    "f32": ctypes.c_float,
    "q20": ctypes.c_int32
}

C_TYPE_NAMES = {
    "f64": "double",
    "f32": "float",
    "q20": "int32_t"
}


# Model parameters and internal states.
# These structures must match residual_generators.h.

class Params_f64(ctypes.Structure):
    _fields_ = [
        ("Rv1", ctypes.c_double),
        ("CT1", ctypes.c_double),
        ("CT2", ctypes.c_double)
    ]


class State_f64(ctypes.Structure):
    _fields_ = [
        ("p1", ctypes.c_double),
        ("p2", ctypes.c_double)
    ]


class Params_f32(ctypes.Structure):
    _fields_ = [
        ("Rv1", ctypes.c_float),
        ("CT1", ctypes.c_float),
        ("CT2", ctypes.c_float)
    ]


class State_f32(ctypes.Structure):
    _fields_ = [
        ("p1", ctypes.c_float),
        ("p2", ctypes.c_float)
    ]


class Params_q20(ctypes.Structure):
    _fields_ = [
        ("Rv1", ctypes.c_int32),
        ("CT1", ctypes.c_int32),
        ("CT2", ctypes.c_int32)
    ]


class State_q20(ctypes.Structure):
    _fields_ = [
        ("p1", ctypes.c_int32),
        ("p2", ctypes.c_int32),
        ("faults", ctypes.c_uint32)
    ]


PARAMETER_TYPES = {
    "f64": Params_f64,
    "f32": Params_f32,
    "q20": Params_q20
}

STATE_TYPES = {
    "f64": State_f64,
    "f32": State_f32,
    "q20": State_q20
}


def quantize_q20(value):
    """Convert a floating-point value to signed Q12.20."""

    magnitude = math.floor(abs(value) * Q_SCALE + 0.5)

    if value < 0:
        quantized_value = -magnitude
    else:
        quantized_value = magnitude

    min_value = -(1 << 31)
    max_value = (1 << 31) - 1

    if quantized_value < min_value or quantized_value > max_value:
        raise ValueError("Input out of Q12.20 range")

    return quantized_value


def convert_value(value, numerical_type):
    """Convert a value to the selected numerical representation."""

    if numerical_type == "q20":
        return quantize_q20(value)

    data_type = CTYPES[numerical_type]

    return data_type(value).value


def read_dataset(file_path):
    """Read sensor measurements and reference residuals."""

    with file_path.open("r") as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    if len(rows) != N_SAMPLES:
        raise ValueError(
            f"{file_path}: expected {N_SAMPLES} samples"
        )

    return rows


def compile_kernels(output_path):
    """Compile the C residual generators as a shared library."""

    compiler = os.environ.get("CC", "cc")

    command = [
        compiler,
        "-std=c11",
        "-O2",
        "-Wall",
        "-Wextra",
        "-Werror",
        "-shared",
        "-fPIC",
        "-ffp-contract=off",
        "-fno-fast-math",
        "-I" + str(INCLUDE_DIR),
        str(SOURCE_DIR / "residual_generators.c"),
        "-o",
        str(output_path)
    ]

    subprocess.run(command, check=True)


def get_residual_generator(library, causality, numerical_type):
    """Configure the interface to a C residual generator."""

    function_name = causality + "_" + numerical_type

    generator = getattr(library, function_name)

    data_type = CTYPES[numerical_type]
    state_type = STATE_TYPES[numerical_type]
    parameter_type = PARAMETER_TYPES[numerical_type]

    generator.argtypes = [
        ctypes.POINTER(data_type),
        ctypes.POINTER(state_type),
        ctypes.POINTER(parameter_type),
        data_type
    ]

    generator.restype = data_type

    return generator


def initialize_model(numerical_type):
    """Initialize model parameters and internal states."""

    state_type = STATE_TYPES[numerical_type]
    parameter_type = PARAMETER_TYPES[numerical_type]

    p1 = convert_value(3.0, numerical_type)
    p2 = convert_value(2.0, numerical_type)

    state = state_type(p1, p2)

    if numerical_type == "q20":
        state.faults = 0

    Rv1 = convert_value(1.0, numerical_type)
    CT1 = convert_value(1.0, numerical_type)
    CT2 = convert_value(1.0, numerical_type)

    parameters = parameter_type(Rv1, CT1, CT2)

    sampling_time = convert_value(
        SAMPLING_TIME,
        numerical_type
    )

    return state, parameters, sampling_time


def prepare_sensor_data(rows, numerical_type):
    """Convert sensor measurements to the selected data type."""

    sensor_data = []

    for row in rows:
        y1 = float(row["y1"])
        y2 = float(row["y2"])
        y3 = float(row["y3"])

        sample = (
            convert_value(y1, numerical_type),
            convert_value(y2, numerical_type),
            convert_value(y3, numerical_type)
        )

        sensor_data.append(sample)

    return sensor_data


def execute_generator(
    generator,
    sensor_data,
    state,
    parameters,
    sampling_time,
    numerical_type
):
    """Execute the C residual generator for all samples."""

    data_type = CTYPES[numerical_type]

    sensor_array_type = data_type * 3

    residuals = []

    for sample in sensor_data:

        sensor_array = sensor_array_type(
            sample[0],
            sample[1],
            sample[2]
        )

        residual = generator(
            sensor_array,
            ctypes.byref(state),
            ctypes.byref(parameters),
            sampling_time
        )

        residuals.append(residual)

    return residuals


def decode_residuals(raw_residuals, numerical_type):
    """Convert residuals to floating-point physical values."""

    values = []

    for residual in raw_residuals:

        if numerical_type == "q20":
            value = residual / Q_SCALE
        else:
            value = residual

        values.append(value)

    return values


def get_reference_residuals(rows, causality):
    """Read the original FDT reference residuals."""

    reference_column = "r_" + causality

    reference = []

    for row in rows:
        reference.append(float(row[reference_column]))

    return reference


def calculate_rms(values):
    """Calculate the root mean square."""

    sum_squares = 0.0

    for value in values:
        sum_squares += value * value

    return math.sqrt(sum_squares / len(values))


def calculate_errors(values, reference):
    """Calculate sample-wise numerical errors."""

    errors = []

    for actual, expected in zip(values, reference):
        error = actual - expected
        errors.append(error)

    return errors


def validate_residuals(values, reference, numerical_type):
    """Validate numerical outputs against the FDT reference."""

    for value in values:

        if not math.isfinite(value):
            raise RuntimeError("Nonfinite residual output")

    if numerical_type == "f64":

        for actual, expected in zip(values, reference):

            error = abs(actual - expected)

            tolerance = 1e-9 + 1e-9 * abs(expected)

            if error > tolerance:
                raise RuntimeError(
                    "F64 differs from original FDT"
                )


def validate_arithmetic(state, causality, numerical_type):
    """Check for fixed-point arithmetic faults."""

    faults = getattr(state, "faults", 0)

    if faults != 0:
        raise RuntimeError(
            f"{causality}/{numerical_type}: "
            f"{faults} arithmetic faults"
        )

    return faults


def select_time_window(values, rows, start_time, end_time):
    """Select residuals within a specified time interval."""

    selected_values = []

    for value, row in zip(values, rows):

        time = float(row["time"])

        if start_time <= time < end_time:
            selected_values.append(value)

    return selected_values


def calculate_metrics(
    values,
    reference,
    rows,
    state,
    parameters,
    faults
):
    """Calculate numerical accuracy and memory requirements."""

    errors = calculate_errors(values, reference)

    max_abs_error = max(abs(error) for error in errors)

    rmse = calculate_rms(errors)

    # Reference interval: 1 s <= t < 5 s
    pre_values = select_time_window(
        values,
        rows,
        1.0,
        5.0
    )

    # Evaluation interval: 6 s <= t < 10 s
    window_values = select_time_window(
        values,
        rows,
        6.0,
        10.0
    )

    metrics = {
        "max_abs_error": max_abs_error,
        "rmse": rmse,
        "rms_pre": calculate_rms(pre_values),
        "rms_window": calculate_rms(window_values),
        "state_bytes": ctypes.sizeof(state),
        "parameter_bytes": ctypes.sizeof(parameters),
        "arithmetic_faults": faults
    }

    return metrics


def run_variant(library, rows, causality, numerical_type):
    """Execute and evaluate one residual generator variant."""

    generator = get_residual_generator(
        library,
        causality,
        numerical_type
    )

    state, parameters, sampling_time = initialize_model(
        numerical_type
    )

    sensor_data = prepare_sensor_data(
        rows,
        numerical_type
    )

    raw_residuals = execute_generator(
        generator,
        sensor_data,
        state,
        parameters,
        sampling_time,
        numerical_type
    )

    residuals = decode_residuals(
        raw_residuals,
        numerical_type
    )

    reference = get_reference_residuals(
        rows,
        causality
    )

    validate_residuals(
        residuals,
        reference,
        numerical_type
    )

    faults = validate_arithmetic(
        state,
        causality,
        numerical_type
    )

    metrics = calculate_metrics(
        residuals,
        reference,
        rows,
        state,
        parameters,
        faults
    )

    return sensor_data, raw_residuals, metrics


def format_c_literal(value, numerical_type):
    """Convert a numerical value to an exact C literal."""

    if numerical_type == "q20":
        return str(value)

    literal = float(value).hex()

    if numerical_type == "f32":
        literal += "f"

    return literal


def append_sensor_vectors(header, sensor_data, numerical_type):
    """Add the sensor input vectors to the C header."""

    c_type = C_TYPE_NAMES[numerical_type]

    header.append(
        f"static const {c_type} "
        f"z_{numerical_type}[{N_SAMPLES}][3] = {{"
    )

    for sample in sensor_data:

        literals = []

        for value in sample:

            literal = format_c_literal(
                value,
                numerical_type
            )

            literals.append(literal)

        sample_string = ", ".join(literals)

        header.append("    {" + sample_string + "},")

    header.append("};")


def append_expected_residuals(
    header,
    residuals,
    causality,
    numerical_type
):
    """Add the expected residuals to the C header."""

    c_type = C_TYPE_NAMES[numerical_type]

    array_name = f"expected_{causality}_{numerical_type}"

    header.append(
        f"static const {c_type} "
        f"{array_name}[{N_SAMPLES}] = {{"
    )

    for residual in residuals:

        literal = format_c_literal(
            residual,
            numerical_type
        )

        header.append("    " + literal + ",")

    header.append("};")


def write_vectors_header(header, scenario):
    """Write the generated Zephyr test vectors."""

    header.append(f"#define N_SAMPLES {N_SAMPLES}")

    header.append(f'#define DATASET_NAME "{scenario}"')

    header.append("#endif")

    file_path = INCLUDE_DIR / "vectors.h"

    content = "\n".join(header) + "\n"

    file_path.write_text(content)


def write_numerical_results(metrics):
    """Write numerical evaluation results to a CSV file."""

    file_path = RESULTS_DIR / "numerical.csv"

    fieldnames = list(metrics[0].keys())

    with file_path.open("w", newline="") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(metrics)


def evaluate_datasets(library, dataset_paths, target_scenario):
    """Evaluate all datasets and prepare the selected target vectors."""

    metrics = []

    header = [
        "#ifndef VECTORS_H",
        "#define VECTORS_H",
        "#include <stdint.h>"
    ]

    for file_path in dataset_paths:

        scenario = file_path.stem

        rows = read_dataset(file_path)

        for causality in CAUSALITIES:

            for numerical_type in NUMERICAL_TYPES:

                sensor_data, residuals, result = run_variant(
                    library,
                    rows,
                    causality,
                    numerical_type
                )

                variant = causality + "_" + numerical_type

                metric_row = {
                    "scenario": scenario,
                    "variant": variant
                }

                metric_row.update(result)

                metrics.append(metric_row)

                # Only generate target vectors for the
                # selected benchmark scenario.
                if scenario != target_scenario:
                    continue

                # Both causalities use identical sensor data.
                # Generate the input vectors only once.
                if causality == "int":

                    append_sensor_vectors(
                        header,
                        sensor_data,
                        numerical_type
                    )

                append_expected_residuals(
                    header,
                    residuals,
                    causality,
                    numerical_type
                )

    return metrics, header


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--scenario",
        default="fV1_noise"
    )

    args = parser.parse_args()

    dataset_paths = sorted(DATASETS_DIR.glob("*.csv"))

    available_scenarios = [
        file_path.stem for file_path in dataset_paths
    ]

    if args.scenario not in available_scenarios:
        parser.error("Unknown scenario")

    RESULTS_DIR.mkdir(exist_ok=True)

    # Compile and load the C implementation.
    with tempfile.TemporaryDirectory() as temp_dir:

        library_path = Path(temp_dir) / "kernels.so"

        compile_kernels(library_path)

        library = ctypes.CDLL(str(library_path))

        metrics, header = evaluate_datasets(
            library,
            dataset_paths,
            args.scenario
        )

    # Generate the files required by the benchmark.
    write_vectors_header(header, args.scenario)

    write_numerical_results(metrics)

    print(
        f"Validated {len(metrics)} scenario/variant combinations; "
        f"target vectors: {args.scenario}"
    )


if __name__ == "__main__":
    main()
