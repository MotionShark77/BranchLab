from meta_perceptron_predictor import MetaPerceptronPredictor

trace = (
    [1] * 200
    + [0] * 200
    + [1, 0] * 100
    + [1] * 200
)

cooldowns = [0, 4, 8, 16]
seeds = range(10)

print("\nMETA-PERCEPTRON COOLDOWN EXPERIMENT")
print("=" * 56)
print(f"{'Cooldown':>10} {'Accuracy':>12} {'Mean Errors':>13} {'Mean Switches':>15}")
print("-" * 56)

for cooldown in cooldowns:
    all_errors = []
    all_switches = []

    for _ in seeds:
        predictor = MetaPerceptronPredictor(
            window_size=16,
            minimum_samples=8,
            learning_rate=0.1,
            switch_margin=0.05,
            switch_cooldown=cooldown,
        )

        errors = 0

        for actual in trace:
            prediction = predictor.predict()

            if prediction != actual:
                errors += 1

            predictor.update(actual)

        all_errors.append(errors)
        all_switches.append(predictor.switch_count)

    mean_errors = sum(all_errors) / len(all_errors)
    mean_switches = sum(all_switches) / len(all_switches)
    accuracy = 100 * (1 - mean_errors / len(trace))

    print(
        f"{cooldown:>10} "
        f"{accuracy:>11.2f}% "
        f"{mean_errors:>13.2f} "
        f"{mean_switches:>15.2f}"
    )
