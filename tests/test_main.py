import os
import tempfile
import json
import main as appmod


def test_mock_charge():
    # even last digit => success
    res = appmod.mock_charge('424242424242', 10.0, 'test')
    assert res['success'] is True
    assert 'transaction_id' in res


def test_mock_geocode_endpoint():
    # ensure the app uses a temporary DB for any writes
    tf = tempfile.NamedTemporaryFile(delete=False)
    tf.close()
    os.environ['ORDERS_DB'] = tf.name
    try:
        client = appmod.app.test_client()
        payload = {'zip': '10001'}
        r = client.post('/mock_geocode', json=payload)
        assert r.status_code == 200
        j = r.get_json()
        assert 'input_coords' in j
        assert 'nearest_warehouses' in j
    finally:
        os.unlink(tf.name)
