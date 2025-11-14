"""Warehouse inventory management."""

# Mock inventory across warehouses
# Structure: warehouse_id -> {sku -> quantity_in_stock}
WAREHOUSE_INVENTORY = {
    "wh_nyc": {
        "widget_001": 150,
        "gadget_123": 45,
        "doohickey_456": 200,
        "thingamajig_789": 30,
    },
    "wh_chi": {
        "widget_001": 120,
        "gadget_123": 80,
        "doohickey_456": 50,
        "thingamajig_789": 95,
    },
    "wh_dal": {
        "widget_001": 200,
        "gadget_123": 30,
        "doohickey_456": 110,
        "thingamajig_789": 60,
    },
    "wh_la": {
        "widget_001": 90,
        "gadget_123": 120,
        "doohickey_456": 75,
        "thingamajig_789": 140,
    },
    "wh_mia": {
        "widget_001": 180,
        "gadget_123": 65,
        "doohickey_456": 95,
        "thingamajig_789": 55,
    },
}


def get_stock(warehouse_id: str, sku: str) -> int:
    """Return quantity in stock for a SKU at a warehouse. Returns 0 if not found."""
    if warehouse_id not in WAREHOUSE_INVENTORY:
        return 0
    return WAREHOUSE_INVENTORY[warehouse_id].get(sku, 0)


def check_availability(warehouse_id: str, items: list) -> dict:
    """Check if all items in an order are available at the warehouse.
    
    Args:
        warehouse_id: The warehouse ID (e.g., 'wh_nyc')
        items: List of dicts with 'sku' and 'quantity' keys
    
    Returns:
        dict with:
            - 'in_stock': list of items available in requested quantity
            - 'out_of_stock': list of items that don't have enough stock
            - 'all_available': bool indicating if all items can be fulfilled
    """
    in_stock = []
    out_of_stock = []

    for item in items:
        sku = item.get('sku')
        qty_needed = item.get('quantity', 0)
        if not sku or qty_needed <= 0:
            continue

        available = get_stock(warehouse_id, sku)
        if available >= qty_needed:
            in_stock.append({
                'sku': sku,
                'quantity_needed': qty_needed,
                'quantity_available': available,
                'status': 'available'
            })
        else:
            out_of_stock.append({
                'sku': sku,
                'quantity_needed': qty_needed,
                'quantity_available': available,
                'status': 'insufficient'
            })

    return {
        'warehouse_id': warehouse_id,
        'in_stock': in_stock,
        'out_of_stock': out_of_stock,
        'all_available': len(out_of_stock) == 0,
    }


def reserve_items(warehouse_id: str, items: list) -> dict:
    """Reserve (decrement) items from warehouse inventory.
    
    Args:
        warehouse_id: The warehouse ID
        items: List of dicts with 'sku' and 'quantity'
    
    Returns:
        dict with 'success': bool and 'reserved': list of updated SKUs
    """
    if warehouse_id not in WAREHOUSE_INVENTORY:
        return {'success': False, 'error': f'Warehouse {warehouse_id} not found'}

    reserved = []
    for item in items:
        sku = item.get('sku')
        qty = item.get('quantity', 0)
        if not sku or qty <= 0:
            continue

        current = WAREHOUSE_INVENTORY[warehouse_id].get(sku, 0)
        if current < qty:
            return {
                'success': False,
                'error': f'Insufficient stock for {sku}',
                'reserved': reserved
            }

        # Decrement stock
        WAREHOUSE_INVENTORY[warehouse_id][sku] = current - qty
        reserved.append({'sku': sku, 'quantity': qty})

    return {'success': True, 'reserved': reserved}


def get_warehouse_inventory(warehouse_id: str) -> dict:
    """Return full inventory for a warehouse."""
    return {
        'warehouse_id': warehouse_id,
        'inventory': WAREHOUSE_INVENTORY.get(warehouse_id, {})
    }
