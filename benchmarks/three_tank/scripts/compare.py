
#!/usr/bin/env python3

"""Compare Renode instruction measurements with numerical host results."""

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"


def read_csv(file_path):
    """Read a CSV file and return its rows."""

    with file_path.open("r") as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    return rows


def load_numerical_results():
    """Load numerical results for each scenario and variant."""

    file_path = RESULTS_DIR / "numerical.csv"
    rows = read_csv(file_path)

    metrics = {}

    for row in rows:
        scenario = row["scenario"]
        variant = row["variant"]

        metrics[(scenario, variant)] = row

    return metrics


def validate_measurements(rows, file_path):
    """Check that all six benchmark variants are present."""

    expected_variants = {
        "int_f64",
        "diff_f64",
        "int_f32",
        "diff_f32",
        "int_q20",
        "diff_q20"
    }

    measured_variants = set()

    for row in rows:
        measured_variants.add(row["variant"])

    if len(rows) != 6 or measured_variants != expected_variants:
        raise ValueError(f"Incomplete benchmark results: {file_path}")


def get_instruction_counts(rows):
    """Collect the instruction count per sample for each variant."""

    instruction_counts = {}

    for row in rows:
        variant = row["variant"]
        instructions = float(row["instructions_per_sample"])

        instruction_counts[variant] = instructions

    return instruction_counts


def calculate_saving(variant, instruction_counts):
    """Calculate instruction savings relative to float64."""

    causality = variant.split("_")[0]

    baseline_variant = causality + "_f64"

    baseline = instruction_counts[baseline_variant]
    instructions = instruction_counts[variant]

    saving = 100.0 * (1.0 - instructions / baseline)

    return saving


def compare_results(numerical_results):
    """Combine Renode measurements and numerical results."""

    comparison_rows = []

    renode_files = sorted(RESULTS_DIR.glob("renode_*.csv"))

    for file_path in renode_files:

        measurements = read_csv(file_path)

        validate_measurements(measurements, file_path)

        instruction_counts = get_instruction_counts(measurements)

        for measurement in measurements:

            scenario = measurement["scenario"]
            variant = measurement["variant"]

            numerical = numerical_results[(scenario, variant)]

            saving = calculate_saving(
                variant,
                instruction_counts
            )

            # Start with the Renode measurements.
            result = measurement.copy()

            # Add the numerical host results.
            for key, value in numerical.items():

                if key not in ("scenario", "variant"):
                    result[key] = value

            result["saving_vs_f64_percent"] = saving

            comparison_rows.append(result)

    return comparison_rows


def write_comparison_csv(rows):
    """Write the combined benchmark results to a CSV file."""

    file_path = RESULTS_DIR / "comparison.csv"

    fieldnames = list(rows[0].keys())

    with file_path.open("w", newline="") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(rows)


def print_comparison(rows):
    """Print the benchmark results as a formatted table."""

    print(
        f'{"scenario":14} '
        f'{"variant":12} '
        f'{"instr/sample":>13} '
        f'{"saving %":>10} '
        f'{"max abs err":>13} '
        f'{"state B":>8}'
    )

    for row in rows:

        scenario = row["scenario"]
        variant = row["variant"]

        instructions = float(row["instructions_per_sample"])
        saving = float(row["saving_vs_f64_percent"])
        max_error = float(row["max_abs_error"])
        state_bytes = row["state_bytes"]

        print(
            f"{scenario:14} "
            f"{variant:12} "
            f"{instructions:13.2f} "
            f"{saving:10.2f} "
            f"{max_error:13.5g} "
            f"{state_bytes:>8}"
        )


def main():

    numerical_results = load_numerical_results()

    comparison_rows = compare_results(numerical_results)

    if not comparison_rows:
        raise SystemExit(
            "No Renode results yet. "
            "Run tests/benchmark.robot first."
        )

    write_comparison_csv(comparison_rows)

    print_comparison(comparison_rows)


if __name__ == "__main__":
    main()
