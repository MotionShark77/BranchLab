def simulate(predictor, trace):
    correct = 0
    total = 0
    results = []

    for actual in trace:
        prediction = predictor.predict()
        was_correct = prediction == actual

        if was_correct:
            correct += 1

        total += 1

        # Capture the predictor's state only if it has one.
        state = getattr(predictor, "state", None)

        results.append({
            "prediction": prediction,
            "actual": actual,
            "correct": was_correct,
            "state": state
        })

        predictor.update(actual)

    accuracy = (correct / total * 100) if total else 0

    return {
        "total": total,
        "correct": correct,
        "mispredictions": total - correct,
        "accuracy": accuracy,
        "results": results
    }
