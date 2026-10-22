from perceptron import PerceptronPredictor


def test_perceptron_learns_alternating_pattern():
    predictor = PerceptronPredictor(history_length=8)

    training_trace = [i % 2 for i in range(200)]

    for actual in training_trace:
        predictor.predict()
        predictor.update(actual)

    test_trace = [i % 2 for i in range(200, 300)]

    correct = 0

    for actual in test_trace:
        prediction = predictor.predict()

        if prediction == actual:
            correct += 1

        predictor.update(actual)

    accuracy = correct / len(test_trace) * 100

    assert accuracy >= 90.0
