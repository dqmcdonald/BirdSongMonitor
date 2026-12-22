# Prints out species list for Christchurch

from datetime import datetime

from birdnet_model import BirdAnalyzer, split_label

# Only list the more likely species; detections use a lower threshold.
THRESHOLD = 0.3


def main():
    """Print the birds BirdNET expects at the recording location."""
    analyzer = BirdAnalyzer()
    labels = analyzer.expected_species(datetime(year=2025, month=9, day=11), THRESHOLD)
    for sn, cn in sorted((split_label(s) for s in labels), key=lambda n: n[1]):
        print(f"{cn:<25} : {sn} ")


if __name__ == '__main__':
    main()
