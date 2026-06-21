from simulation_data import (
    run_simulation,
    write_simulation_data,
    write_text_report,
)

if __name__ == "__main__":
    simulation_data = run_simulation("inputs/input4.txt")
    write_simulation_data("simulation_data.json", simulation_data)
    write_text_report("simulation_report.txt", simulation_data)

    print(
        "Simulation Complete. "
        f"Total Network Lifetime: {simulation_data['metadata']['total_lifetime']} ticks."
    )
