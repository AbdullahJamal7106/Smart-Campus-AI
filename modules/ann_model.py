# ann_model.py - Member 1: ANN Priority Prediction Module
import numpy as np

PRIORITY_CLASSES = ["Urgent", "High", "Normal", "Low"]


def generate_training_data(samples_per_class=60, seed=42):
    """
    Generates realistic labeled campus request vectors [x1..x7] across
    four priority levels (Urgent, High, Normal, Low) for training both models.
    """
    rng = np.random.default_rng(seed)
    features_list = []
    mlp_labels = []
    perceptron_labels = []

    for _ in range(samples_per_class):
        # Class 0: Urgent (high severity & time sensitivity, staff/instructor or emergency)
        x_urgent = [
            rng.choice([0.7, 1.0]),
            rng.uniform(0.8, 1.0),
            rng.uniform(0.8, 1.0),
            rng.uniform(0.8, 1.0),
            rng.uniform(0.5, 1.0),
            rng.uniform(0.2, 0.9),
            1.0
        ]
        features_list.append(x_urgent)
        mlp_labels.append([1, 0, 0, 0])
        perceptron_labels.append(1)

        # Class 1: High (important academic/lab booking or moderately urgent request)
        x_high = [
            rng.choice([0.3, 0.7, 1.0]),
            rng.uniform(0.6, 0.85),
            rng.uniform(0.55, 0.8),
            rng.uniform(0.6, 0.85),
            rng.uniform(0.3, 0.75),
            rng.uniform(0.3, 0.8),
            1.0
        ]
        features_list.append(x_high)
        mlp_labels.append([0, 1, 0, 0])
        perceptron_labels.append(0)

        # Class 2: Normal (standard booking or eligibility check)
        x_normal = [
            rng.choice([0.3, 0.7]),
            rng.uniform(0.4, 0.65),
            rng.uniform(0.3, 0.55),
            rng.uniform(0.3, 0.6),
            rng.uniform(0.2, 0.6),
            rng.uniform(0.2, 0.7),
            rng.choice([0.0, 1.0])
        ]
        features_list.append(x_normal)
        mlp_labels.append([0, 0, 1, 0])
        perceptron_labels.append(0)

        # Class 3: Low (routine navigation or low-urgency query)
        x_low = [
            0.3,
            rng.uniform(0.2, 0.4),
            rng.uniform(0.0, 0.35),
            rng.uniform(0.0, 0.35),
            rng.uniform(0.0, 0.4),
            rng.uniform(0.1, 0.6),
            rng.choice([0.0, 1.0])
        ]
        features_list.append(x_low)
        mlp_labels.append([0, 0, 0, 1])
        perceptron_labels.append(0)

    return (
        np.array(features_list, dtype=float),
        np.array(mlp_labels, dtype=float),
        np.array(perceptron_labels, dtype=int)
    )


class BinaryPerceptron:
    """
    Single-layer Perceptron baseline model that classifies a 7-feature
    campus request into Urgent (1) or Not Urgent (0).
    """

    def __init__(self, input_size=7, learning_rate=0.05, epochs=100):
        self.weights = np.zeros(input_size, dtype=float)
        self.bias = 0.0
        self.lr = learning_rate
        self.epochs = epochs

    def step_activation(self, z):
        """Returns 1 if weighted sum >= 0, otherwise 0."""
        return 1 if z >= 0 else 0

    def train(self, X, y):
        """Trains the Perceptron weights and bias using the Perceptron update rule."""
        for _ in range(self.epochs):
            for xi, target in zip(X, y):
                z = np.dot(xi, self.weights) + self.bias
                pred = self.step_activation(z)
                error = target - pred
                if error != 0:
                    self.weights += self.lr * error * xi
                    self.bias += self.lr * error

    def predict(self, features):
        """Predicts binary urgency (0 or 1) for a single 7-element feature vector."""
        x = np.array(features, dtype=float)
        z = float(np.dot(x, self.weights) + self.bias)
        return self.step_activation(z)


class MulticlassMLP:
    """
    Multi-Layer Perceptron matching the project architecture:
    Input (7) -> Hidden Layer 1 (4, ReLU) -> Hidden Layer 2 (3, ReLU) -> Output (4, Softmax).
    """

    def __init__(self, seed=42):
        rng = np.random.default_rng(seed)
        self.W1 = rng.normal(0, 0.4, (7, 4))
        self.b1 = np.zeros((1, 4))
        self.W2 = rng.normal(0, 0.4, (4, 3))
        self.b2 = np.zeros((1, 3))
        self.W3 = rng.normal(0, 0.4, (3, 4))
        self.b3 = np.zeros((1, 4))

    def relu(self, z):
        """Applies ReLU activation element-wise."""
        return np.maximum(0.0, z)

    def relu_derivative(self, z):
        """Computes gradient of ReLU activation."""
        return (z > 0).astype(float)

    def softmax(self, z):
        """Converts raw output logits into class probabilities summing to 1."""
        shifted = z - np.max(z, axis=1, keepdims=True)
        exp_scores = np.exp(shifted)
        return exp_scores / np.sum(exp_scores, axis=1, keepdims=True)

    def train(self, X, y_onehot, learning_rate=0.05, epochs=600):
        """Trains the MLP using forward pass and backpropagation."""
        num_samples = X.shape[0]
        for _ in range(epochs):
            # Forward pass
            z1 = X @ self.W1 + self.b1
            a1 = self.relu(z1)
            z2 = a1 @ self.W2 + self.b2
            a2 = self.relu(z2)
            z3 = a2 @ self.W3 + self.b3
            probs = self.softmax(z3)

            # Backward pass (cross-entropy gradient)
            dz3 = (probs - y_onehot) / num_samples
            dW3 = a2.T @ dz3
            db3 = np.sum(dz3, axis=0, keepdims=True)

            da2 = dz3 @ self.W3.T
            dz2 = da2 * self.relu_derivative(z2)
            dW2 = a1.T @ dz2
            db2 = np.sum(dz2, axis=0, keepdims=True)

            da1 = dz2 @ self.W2.T
            dz1 = da1 * self.relu_derivative(z1)
            dW1 = X.T @ dz1
            db1 = np.sum(dz1, axis=0, keepdims=True)

            # Update weights and biases
            self.W3 -= learning_rate * dW3
            self.b3 -= learning_rate * db3
            self.W2 -= learning_rate * dW2
            self.b2 -= learning_rate * db2
            self.W1 -= learning_rate * dW1
            self.b1 -= learning_rate * db1

    def predict_proba(self, features):
        """Returns probability array across [Urgent, High, Normal, Low]."""
        x = np.array(features, dtype=float).reshape(1, 7)
        a1 = self.relu(x @ self.W1 + self.b1)
        a2 = self.relu(a1 @ self.W2 + self.b2)
        probs = self.softmax(a2 @ self.W3 + self.b3)[0]
        return probs


# Initialize and train both models once when module is imported
_X_train, _y_mlp, _y_perc = generate_training_data()
perceptron_model = BinaryPerceptron()
perceptron_model.train(_X_train, _y_perc)

mlp_model = MulticlassMLP()
mlp_model.train(_X_train, _y_mlp)


def predict_priority(features):
    """
    Runs both the Perceptron baseline and MLP operational model on a 7-feature vector.
    Returns dictionary matching Member 3's contract: {"priority": str, "confidence": float, ...}.
    """
    try:
        if not isinstance(features, (list, tuple, np.ndarray)) or len(features) != 7:
            raise ValueError("ANN requires exactly 7 numeric features.")

        binary_urgent = perceptron_model.predict(features)
        probs = mlp_model.predict_proba(features)

        best_idx = int(np.argmax(probs))
        priority_label = PRIORITY_CLASSES[best_idx]
        confidence_score = round(float(probs[best_idx]), 2)

        return {
            "priority": priority_label,
            "confidence": confidence_score,
            "perceptron_urgent": bool(binary_urgent == 1),
            "probabilities": {
                PRIORITY_CLASSES[i]: round(float(probs[i]), 3) for i in range(4)
            }
        }
    except Exception as exc:
        return {
            "priority": "Normal",
            "confidence": 0.50,
            "perceptron_urgent": False,
            "error": str(exc)
        }


# Quick standalone check when running this file directly
if __name__ == "__main__":
    urgent_sample = [1.0, 1.0, 0.95, 0.9, 0.8, 0.5, 1.0]
    low_sample = [0.3, 0.2, 0.1, 0.1, 0.2, 0.3, 1.0]

    print("Urgent test output:", predict_priority(urgent_sample))
    print("Low test output:   ", predict_priority(low_sample))