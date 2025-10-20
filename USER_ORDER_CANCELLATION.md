# User Order Cancellation Feature

## Overview
Users can now cancel their own orders at any time before fulfillment. If the order was already approved (with reserved stock), the cancellation will automatically release the reserved stock back to the available pool.

## New Order Status: CANCELLED

Added `CANCELLED` to the `OrderStatus` enum:
```python
class OrderStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    FULFILLED = "FULFILLED"
    CANCELLED = "CANCELLED"  # New status
```

## User Cancellation Rules

### When Can Users Cancel?
Users can cancel orders with status:
- ✅ **PENDING** - Order not yet reviewed by admin
- ✅ **APPROVED** - Order approved but not yet fulfilled

### When Can't Users Cancel?
Users cannot cancel orders with status:
- ❌ **FULFILLED** - Order already completed and dispensed
- ❌ **REJECTED** - Order already rejected by admin
- ❌ **CANCELLED** - Order already cancelled

## Stock Reservation Handling

### Cancelling PENDING Orders
- **No stock changes** - Stock was never reserved
- Order status changes to `CANCELLED`
- Stock remains fully available to all users

```
Example:
User orders 10 units (PENDING)
  → Stock: qty_on_hand=50, qty_reserved=0, qty_available=50
User cancels order
  → Stock: qty_on_hand=50, qty_reserved=0, qty_available=50 (no change)
```

### Cancelling APPROVED Orders
- **Releases reserved stock** using FIFO (same order as reservation)
- Decreases `qty_reserved` back to available pool
- Order status changes to `CANCELLED`
- Stock becomes available for other users

```
Example:
User orders 10 units (PENDING)
  → Stock: qty_on_hand=50, qty_reserved=0, qty_available=50
Admin approves order (APPROVED)
  → Stock: qty_on_hand=50, qty_reserved=10, qty_available=40
User cancels order (CANCELLED)
  → Stock: qty_on_hand=50, qty_reserved=0, qty_available=50 (freed up!)
```

## User Interface

### My Orders Page (`my_orders.html`)
- Shows **Cancel Order** button for PENDING and APPROVED orders
- Button appears next to the order status badge
- Confirmation dialog warns user before cancellation
- Special message for approved orders: "Reserved stock will be released back"

**Button Appearance:**
```html
✕ Cancel Order  (Red button, only visible for PENDING/APPROVED)
```

**Confirmation Messages:**
- PENDING: "Are you sure you want to cancel this order?"
- APPROVED: "Are you sure you want to cancel this order? Reserved stock will be released back."

### Status Badge Colors
- **PENDING**: Yellow background (`bg-yellow-100 text-yellow-800`)
- **APPROVED**: Green background (`bg-green-100 text-green-800`)
- **REJECTED**: Red background (`bg-red-100 text-red-800`)
- **CANCELLED**: Gray background (`bg-gray-100 text-gray-800`)
- **FULFILLED**: Blue background (`bg-blue-100 text-blue-800`)

### Admin Orders Page (`admin_orders.html`)
- CANCELLED orders appear with gray left border
- Gray status badge shows "CANCELLED"
- No action buttons (like REJECTED/FULFILLED orders)

## API Endpoint

### `POST /web/api/orders/{order_id}/cancel`

**Authentication**: Requires logged-in user (`get_current_user`)

**Authorization**: User can only cancel their own orders

**Parameters**:
- `order_id` (path parameter): ID of the order to cancel

**Validation**:
1. Order must exist (404 if not found)
2. Order must belong to current user (403 if not owner)
3. Order status must be PENDING or APPROVED (400 if already fulfilled/rejected/cancelled)

**Actions**:
1. If order status is **APPROVED**, release reserved stock:
   - Load all order items
   - For each item, find stock lots with reserved quantity (FIFO order)
   - Decrease `qty_reserved` to release stock back
2. Update order status to `CANCELLED`
3. Update `updated_at` timestamp
4. Redirect to My Orders page

**Stock Release Logic** (FIFO):
```python
# Get stock lots with reserved stock (sorted by expiry date)
stock_lots = select(StockLot)
    .where(StockLot.item_id == item_id)
    .where(StockLot.qty_reserved > 0)
    .order_by(StockLot.expiry_date)

# Release reserved stock from lots using FIFO
for stock_lot in stock_lots:
    quantity_to_unreserve = min(remaining_quantity, stock_lot.qty_reserved)
    stock_lot.qty_reserved -= quantity_to_unreserve
    remaining_quantity -= quantity_to_unreserve
```

**Success Response**: Redirects to `/web/orders/my` (302)

**Error Responses**:
- `404 Not Found`: Order doesn't exist
- `403 Forbidden`: User doesn't own this order
- `400 Bad Request`: Order status doesn't allow cancellation

## Complete Order Lifecycle

### 1. User Creates Order (PENDING)
- User places order
- Stock validation checks `qty_available`
- No stock changes
- **User can cancel** ✅

### 2. Admin Approves (APPROVED)
- Admin approves order
- Stock is reserved (increases `qty_reserved`)
- Stock unavailable to others
- **User can still cancel** ✅

### 3. User Cancels (CANCELLED)
- User clicks cancel button
- If approved, reserved stock is released
- Order marked as cancelled
- Stock available again

### 4. Admin Fulfills (FULFILLED)
- Admin marks as fulfilled
- Stock deducted from `qty_on_hand`
- Reserved stock released
- **User cannot cancel** ❌

### 5. Admin Rejects (REJECTED)
- Admin rejects order
- If approved, reserved stock released
- **User cannot cancel** ❌

## Example Scenarios

### Scenario 1: Cancel Before Approval
```
1. User orders 10 Paracetamol (PENDING)
2. User changes mind, clicks "Cancel Order"
3. Order status → CANCELLED
4. No stock changes (was never reserved)
5. Admin sees cancelled order, no action needed
```

### Scenario 2: Cancel After Approval
```
1. User orders 10 Paracetamol (PENDING)
   Stock: available=50, reserved=0
2. Admin approves (APPROVED)
   Stock: available=40, reserved=10
3. User realizes they don't need it, clicks "Cancel Order"
4. Confirmation: "Reserved stock will be released back"
5. Order status → CANCELLED
   Stock: available=50, reserved=0 (released!)
6. Another user can now order those 10 units
```

### Scenario 3: Cannot Cancel After Fulfillment
```
1. User orders 10 Paracetamol (PENDING)
2. Admin approves (APPROVED)
3. Admin marks as fulfilled (FULFILLED)
4. User tries to cancel → ❌ No cancel button shown
5. Order cannot be cancelled (already dispensed)
```

## Benefits

### For Users:
✅ **Flexibility** - Can cancel orders they no longer need  
✅ **Control** - Self-service without admin intervention  
✅ **Transparency** - Clear confirmation of stock release  

### For System:
✅ **Stock efficiency** - Reserved stock doesn't sit idle  
✅ **Data integrity** - Automatic stock release prevents manual errors  
✅ **Order accuracy** - Reduces clutter from unwanted pending orders  

### For Pharmacy:
✅ **Better inventory** - Stock freed up quickly for other users  
✅ **Less admin work** - Users handle their own cancellations  
✅ **Accurate reporting** - Clear distinction between rejected vs cancelled orders  

## Differences: REJECTED vs CANCELLED

| Aspect | REJECTED | CANCELLED |
|--------|----------|-----------|
| **Who initiates** | Admin | User (self) |
| **When can happen** | PENDING or APPROVED | PENDING or APPROVED |
| **Why happens** | Order cannot be fulfilled | User no longer needs it |
| **Stock release** | Yes (if approved) | Yes (if approved) |
| **Shown to user** | "Order rejected by admin" | "You cancelled this order" |

## Files Modified

1. **`app/models/order.py`**:
   - Added `CANCELLED` to `OrderStatus` enum

2. **`app/api/web.py`**:
   - Added `cancel_order()` endpoint at `/web/api/orders/{order_id}/cancel`
   - Authorization check (user must own order)
   - Status validation (only PENDING/APPROVED can be cancelled)
   - Stock release logic (same as reject, but for user-initiated)

3. **`app/web/templates/my_orders.html`**:
   - Added "Cancel Order" button for PENDING/APPROVED orders
   - Added confirmation dialog with dynamic message
   - Added CANCELLED status badge styling

4. **`app/web/templates/admin_orders.html`**:
   - Added CANCELLED status badge styling
   - Added gray border for cancelled orders

## Database Impact

No schema changes required - using existing `OrderStatus` field that stores string values.

## Testing Checklist

- [ ] Cancel PENDING order - should succeed without stock changes
- [ ] Cancel APPROVED order - should release reserved stock
- [ ] Try to cancel FULFILLED order - should not show cancel button
- [ ] Try to cancel REJECTED order - should not show cancel button
- [ ] Try to cancel someone else's order - should return 403 error
- [ ] Cancel order with multiple items - should release all reserved stock
- [ ] Check stock availability after cancellation - should increase
- [ ] Verify FIFO order maintained during stock release
- [ ] Check admin view shows CANCELLED orders properly
- [ ] Verify confirmation dialog shows correct message
