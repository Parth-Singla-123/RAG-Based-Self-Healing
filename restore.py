import os
import subprocess

base = "cicd-benchmark"

files = {
    "src/data_processor.py": "def calculate_moving_average(data, window_size):\n    return [sum(data[i:i+window_size])/window_size for i in range(len(data) - window_size)]\n",
    "tests/test_data_processor.py": "from data_processor import calculate_moving_average\ndef test_moving_average():\n    assert calculate_moving_average([10, 20, 30, 40], 2) == [15.0, 25.0, 35.0]\n",
    "src/order_parser.py": "def get_total_price(order_dict):\n    return sum(item['price'] for item in order_dict.get('items'))\n",
    "tests/test_order_parser.py": "from order_parser import get_total_price\ndef test_missing_items():\n    assert get_total_price({'id': 1}) == 0\n",
    "src/db_connector.py": "import os\ndef connect_to_db():\n    host = os.environ.get('DB_HOST', '127.0.0.1')\n    if host == 'localhost':\n        raise ConnectionError('Cannot connect to localhost')\n    return True\n",
    "tests/test_db_connector.py": "import os\nfrom db_connector import connect_to_db\ndef test_db_connection():\n    os.environ['DB_HOST'] = 'localhost'\n    assert connect_to_db() is True\n",
    "pytest.ini": "[pytest]\npythonpath = src\n"
}

for filepath, content in files.items():
    full_path = os.path.join(base, filepath)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w") as f:
        f.write(content)

subprocess.run(["git", "add", "."], cwd=base)
subprocess.run(["git", "commit", "-m", "Save complex benchmarks"], cwd=base)
print("✅ Benchmarks restored and committed to Git permanently!")