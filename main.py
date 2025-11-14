from flask import Flask, request, jsonify
import logging
import os
import orders_db
import warehouse
import localization
import uuid

logging.basicConfig(level=logging.INFO)  # or DEBUG for more verbosity

logger = logging.getLogger(__name__)
app = Flask(__name__)
orders_db.init_db()

# Bind helpers from locale module
HAS_GEOPY = getattr(localization, 'HAS_GEOPY', False)
geocode_mock = localization.geocode_mock
find_nearest_warehouses = localization.find_nearest_warehouses


def find_nearest_warehouse(lat, lon):
    """Return the single nearest warehouse (warehouse_dict, distance) or (None, None)."""
    lst = find_nearest_warehouses(lat, lon, count=1)
    if not lst:
        return None, None
    return lst[0]

# In-memory DB for testing; override with ORDERS_DB env var for file-based persistence
DATABASE = "file::memory:?cache=shared"
DEFAULT_DB = getattr(orders_db, 'DEFAULT_DB', 'orders.db')

# ---------------------------------------------------------------------------
# Flask endpoints
# ---------------------------------------------------------------------------

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'}), 200

# Expect Payloads like:
#   {   
#      "user_id": "12345",
#       "address": "350 5th Ave, New York, NY", 
#       "items": [ 
#           {"sku": "widget_001", "quantity": 2},
#           {"sku": "gadget_123", "quantity": 1} 
#       ],
#   }
@app.route('/orders', methods=['POST'])
def create_orders():
    """Example orders endpoint that uses the mock geocoder to pick a warehouse.

    Expects JSON with a shipping address/zip or lat/lon.
    """
    payload = request.get_json(silent=True) or {}
    
    # use the shipping address to get the geocoordinates to then use to sort for the closest warehouses
    coords = geocode_mock(payload)
    if coords is None:
        return jsonify({'error': 'could not geocode shipping info'}), 400

    lat, lon = coords
    assigned_warehouses = find_nearest_warehouses(lat, lon)

    # check the inventory for each of the assigned warehouses (closest first)
    items = payload.get('items', [])
    assigned_warehouse = None
    distance_miles = None
    for wh, dist in assigned_warehouses:
        inventory_result = warehouse.check_availability(wh['id'], items)
        if inventory_result.get('all_available'):
            assigned_warehouse = wh
            distance_miles = dist
            break
    else:
        return jsonify({'error': 'no warehouse with all items available'}), 400

    payment_response = mock_charge("2123456789012", 100.00, "Order payment")
    if not payment_response.get('success'):
        return jsonify({'error': 'payment failed', 'details': payment_response.get('error')}), 402
    transaction_id = payment_response.get('transaction_id')

    # Persist the order to the DB (path can be supplied via ORDERS_DB env var)
    db_path = os.environ.get('ORDERS_DB', 'orders.db')
    try:
        row_id = orders_db.insert_order(
            db_path=db_path,
            payload=payload,
            assigned_warehouse_id=assigned_warehouse.get('id') if assigned_warehouse else None,
            distance_miles=distance_miles,
            shipping_lat=lat,
            shipping_lon=lon,
            transaction_id=transaction_id,
        )
    except Exception as e:
        # Log and continue; don't break order creation for DB errors in this mock
        logger.exception('Failed to persist order to DB: %s', e)
        row_id = None

    # Optionally attach transaction id to the persisted order (best-effort, ignore errors)
    if row_id is not None:
        try:
            orders_db.update_order_payment(db_path=db_path, order_id=row_id, transaction_id=transaction_id, amount=payment_response.get('amount'))
        except Exception:
            logger.debug("Failed to persist mock payment info for order %s", row_id)

    # Here you would create the order and assign warehouse; we return info and DB id
    return jsonify({
        'assigned_warehouse': assigned_warehouse,
        'distance_miles': round(distance_miles, 2),
        'shipping_coords': {'lat': lat, 'lon': lon},
        'order_row_id': row_id,
    })

# Get single order by ID
@app.route('/orders/<order_id>', methods=['GET'])
def get_order(order_id):
    # Placeholder for getting an order by ID
    db_path = os.environ.get('ORDERS_DB', 'orders.db')
    try:
        order = orders_db.get_order(db_path=db_path, order_id=int(order_id))
        logget.info("Retrieved order %s", order_id)
    except Exception:
        logger.debug("Failed to retrieve order %s", order_id)

    return jsonify({'order': order, 'status': 'success'}), 200

#  Testing geocode by sending an address, zipcode or lat/lon
#   {   
#       "address": "350 5th Ave, New York, NY", 
#       "zip": "10001",
#       "latitude": 40.7484,
#       "longitude": -73.9857
#   }

@app.route('/mock_geocode', methods=['POST'])
def mock_geocode_endpoint():
    """POST JSON with zip/address or latitude/longitude and return nearest warehouse."""
    payload = request.get_json(silent=True) or {}
    coords = geocode_mock(payload)
    if coords is None:
        return jsonify({'error': 'could not geocode payload', 'payload': payload}), 400

    lat, lon = coords
    assigned_warehouses = find_nearest_warehouses(lat, lon)
    return jsonify({
        'input_coords': {'lat': lat, 'lon': lon},
        'nearest_warehouses': assigned_warehouses,
    })

# The payments API takes as input a credit card number, amount, and description
def mock_charge(card_number: str, amount: float, description: str) -> dict:
    """Simulate calling a payments API. Deterministic: card succeeds if last digit is even."""
    if not card_number or len(card_number) < 12:
        return {'success': False, 'error': 'invalid_card'}
    try:
        last_digit = int(card_number[-1])
    except Exception:
        return {'success': False, 'error': 'invalid_card_format'}
    if last_digit % 2 == 0:
        return {'success': True, 'transaction_id': str(uuid.uuid4()), 'amount': round(amount, 2)}
    return {'success': False, 'error': 'card_declined'}


def _run_smoke_tests():
    """Run smoke tests for geocoding and warehouse logic."""
    tests = [
        {'zip': '10001'},
        {'address': 'Chicago, IL'},
        {'address': '350 5th Ave, New York, NY'},  # Full address for real geocoding
        {'address': 'Austin, TX'},  # Austin -> Dallas fallback
        {'latitude': 34.0, 'longitude': -118.25},
        {'zip': '00000'},
    ]
    print(f"\n{'='*60}\nSmoke Tests (geopy available: {HAS_GEOPY})\n{'='*60}")
    for t in tests:
        coords = geocode_mock(t)
        print(f'\nINPUT: {t}')
        if not coords:
            print('  geocode: UNKNOWN')
            continue
        lat, lon = coords
        assigned_warehouse, dist = find_nearest_warehouse(lat, lon)
        print(f"  geocode -> ({lat:.4f}, {lon:.4f})")
        print(f"  nearest -> {assigned_warehouse['name']} ({assigned_warehouse['city']}), {dist:.2f} miles")

    # Test inventory checks
    print(f"\n{'='*60}\nInventory Check Tests\n{'='*60}")
    test_items = [
        {'sku': 'widget_001', 'quantity': 2},
        {'sku': 'gadget_123', 'quantity': 1},
        {'sku': 'nonexistent_sku', 'quantity': 5},
    ]
    for wh_id in ['wh_nyc', 'wh_dal']:
        result = warehouse.check_availability(wh_id, test_items)
        print(f"\n{wh_id}:")
        print(f"  Available: {len(result['in_stock'])} items")
        print(f"  Unavailable: {len(result['out_of_stock'])} items")
        print(f"  All available: {result['all_available']}")


if __name__ == "__main__":
    # Allow running quick smoke tests by setting TEST=1 in the environment.
    if os.environ.get('TEST') == '1':
        _run_smoke_tests()
    else:
        # Load config if present, then run the Flask app
        try:
            app.config.from_object('config')
        except Exception:
            logger.info('No config module found; using default Flask settings')
        app.run(host='0.0.0.0', port=5000, debug=True)