# Stock Reservation System

## Overview
The pharmacy system now implements a proper stock reservation mechanism that prevents double-booking of inventory. When an admin **approves** an order, the stock is **reserved** but not yet dispensed. This ensures other users cannot order the same stock while it's being prepared for fulfillment.

## How It Works

### Stock Lot Fields
Each `StockLot` has three key quantities:
- **`qty_on_hand`**: Physical stock in the location
- **`qty_reserved`**: Stock allocated to approved orders (not yet dispensed)
- **`qty_available`**: Calculated as `qty_on_hand - qty_reserved` (what's actually available for new orders)

### Order Lifecycle with Reservations

#### 1. Order Creation (PENDING Status)
**User Action**: User places an order  
**System Action**: 
- Validates requested quantity against `qty_available` 
- Creates order with status = `PENDING`
- **No stock changes yet** - stock remains fully available

```
Example: 
- Paracetamol: qty_on_hand=50, qty_reserved=0, qty_available=50
- User orders 10 units → Order created but stock unchanged
```

#### 2. Order Approval (APPROVED Status)
**Admin Action**: Admin approves the order  
**System Action**: 
- **Reserves stock** using FIFO (First In First Out by expiry date)
- Increases `qty_reserved` across stock lots
- Order status changes to `APPROVED`
- Stock becomes unavailable to other users

```
Example:
- Admin approves order for 10 units
- StockLot #1: qty_on_hand=50, qty_reserved=0 → 10, qty_available=50 → 40
- Other users now see only 40 units available
```

**FIFO Reservation Logic**:
```python
# Gets lots sorted by expiry_date (oldest first)
stock_lots = select(StockLot)
    .where(StockLot.item_id == item_id)
    .where(StockLot.qty_on_hand > StockLot.qty_reserved)
    .order_by(StockLot.expiry_date)

# Reserves from oldest lots first
for stock_lot in stock_lots:
    available_in_lot = stock_lot.qty_on_hand - stock_lot.qty_reserved
    quantity_to_reserve = min(remaining_quantity, available_in_lot)
    stock_lot.qty_reserved += quantity_to_reserve
```

#### 3. Order Fulfillment (FULFILLED Status)
**Admin Action**: Admin marks order as fulfilled (medicine dispensed)  
**System Action**: 
- **Deducts from `qty_on_hand`** (physical stock leaves)
- **Releases from `qty_reserved`** (no longer just reserved, actually gone)
- Order status changes to `FULFILLED`

```
Example:
- Admin fulfills order for 10 units
- StockLot #1: qty_on_hand=50 → 40, qty_reserved=10 → 0, qty_available=40 (unchanged)
- Stock is now physically dispensed
```

#### 4. Order Rejection (REJECTED Status)
**Admin Action**: Admin rejects the order  
**System Action**: 
- **Releases reserved stock** back to available pool
- Decreases `qty_reserved` to zero for that order
- Order status changes to `REJECTED`
- Stock becomes available again

```
Example:
- Admin rejects approved order for 10 units
- StockLot #1: qty_on_hand=50, qty_reserved=10 → 0, qty_available=40 → 50
- Stock is now available for other users again
```

#### 5. User Order Cancellation (CANCELLED Status) ⭐ NEW
**User Action**: User cancels their own order  
**System Action**: 
- **Validates** user owns the order and status is PENDING or APPROVED
- **Releases reserved stock** if order was approved (same logic as rejection)
- Decreases `qty_reserved` back to available pool
- Order status changes to `CANCELLED`
- Stock becomes available again

```
Example:
- User cancels their approved order for 10 units
- StockLot #1: qty_on_hand=50, qty_reserved=10 → 0, qty_available=40 → 50
- Stock is now available for other users again
- User sees "CANCELLED" status on their order
```

**Cancellation Rules**:
- ✅ Can cancel: PENDING, APPROVED orders
- ❌ Cannot cancel: FULFILLED, REJECTED, CANCELLED orders
- Only user who created the order can cancel it

## Complete Example Scenario

### Initial State
```
Medicine: Paracetamol 500mg
StockLot #1 (Expiry: 2025-12-31): 
  - qty_on_hand: 50
  - qty_reserved: 0
  - qty_available: 50
```

### User A Orders 10 Units (PENDING)
```
Order #101: 10 units, Status: PENDING
StockLot #1:
  - qty_on_hand: 50 (unchanged)
  - qty_reserved: 0 (unchanged)
  - qty_available: 50 (still fully available)
```

### Admin Approves Order #101 (APPROVED)
```
Order #101: 10 units, Status: APPROVED
StockLot #1:
  - qty_on_hand: 50 (still there physically)
  - qty_reserved: 10 (↑ reserved for Order #101)
  - qty_available: 40 (↓ other users can only order 40)
```

### User B Tries to Order 45 Units
```
❌ BLOCKED by validation!
Available stock: 40 units (50 - 10 reserved)
Requested: 45 units
Error: "Insufficient stock - only 40 available"
```

### User B Orders 30 Units Instead (PENDING)
```
Order #102: 30 units, Status: PENDING
StockLot #1:
  - qty_on_hand: 50
  - qty_reserved: 10 (only Order #101 is approved)
  - qty_available: 40
```

### Admin Approves Order #102 (APPROVED)
```
Order #102: 30 units, Status: APPROVED
StockLot #1:
  - qty_on_hand: 50
  - qty_reserved: 40 (↑ 10 from #101 + 30 from #102)
  - qty_available: 10 (↓ only 10 left for others)
```

### Admin Fulfills Order #101 (FULFILLED)
```
Order #101: 10 units, Status: FULFILLED
StockLot #1:
  - qty_on_hand: 40 (↓ physically dispensed)
  - qty_reserved: 30 (↓ released #101's 10, #102's 30 still reserved)
  - qty_available: 10 (unchanged - was already reserved)
```

### Admin Rejects Order #102 (REJECTED)
```
Order #102: 30 units, Status: REJECTED
StockLot #1:
  - qty_on_hand: 40 (unchanged)
  - qty_reserved: 0 (↓ released #102's 30)
  - qty_available: 40 (↑ stock freed up for new orders)
```

## Benefits

### 1. **Prevents Double-Booking**
Once an order is approved, that stock is locked. Other users cannot order it.

### 2. **Accurate Availability**
Users always see real-time available stock: `qty_on_hand - qty_reserved`

### 3. **FIFO Compliance**
Reservations and deductions happen from oldest expiry dates first, reducing waste.

### 4. **Reversible Approvals**
If an admin approves by mistake, rejecting releases the stock immediately.

### 5. **Separation of Concerns**
- **Approval** = "We commit to fulfilling this"
- **Fulfillment** = "Medicine has been handed over"

## API Endpoints Modified

### `/web/api/orders/create` (POST)
- Validates against `qty_available` (not just `qty_on_hand`)
- Prevents ordering reserved stock

### `/web/api/admin/orders/{order_id}/approve` (POST)
- Reserves stock using FIFO
- Increases `qty_reserved` on relevant stock lots

### `/web/api/admin/orders/{order_id}/fulfill` (POST)
- Deducts from `qty_on_hand`
- Releases from `qty_reserved`

### `/web/api/admin/orders/{order_id}/reject` (POST)
- Releases `qty_reserved` back to available pool
- Only affects previously approved orders

### `/web/api/items` (GET)
- Returns `available_stock` calculated as sum of `qty_available` across all lots

## Technical Details

### Reservation Algorithm (FIFO)
```python
# Sort by expiry_date to reserve from oldest lots first
stock_lots = select(StockLot)
    .where(StockLot.item_id == item_id)
    .where(StockLot.qty_on_hand > StockLot.qty_reserved)
    .order_by(StockLot.expiry_date)

# Reserve across multiple lots if needed
for stock_lot in stock_lots:
    available_in_lot = stock_lot.qty_on_hand - stock_lot.qty_reserved
    quantity_to_reserve = min(remaining_quantity, available_in_lot)
    stock_lot.qty_reserved += quantity_to_reserve
    remaining_quantity -= quantity_to_reserve
```

### Fulfillment Algorithm
```python
# Deduct from qty_on_hand (physical stock)
stock_lot.qty_on_hand -= quantity_to_deduct

# Release from qty_reserved (free up the reservation)
if stock_lot.qty_reserved > 0:
    quantity_to_unreserve = min(quantity_to_deduct, stock_lot.qty_reserved)
    stock_lot.qty_reserved -= quantity_to_unreserve
```

### Release Algorithm
```python
# Only release if order was previously approved
if order.status == OrderStatus.APPROVED:
    for stock_lot in stock_lots:
        quantity_to_unreserve = min(remaining_quantity, stock_lot.qty_reserved)
        stock_lot.qty_reserved -= quantity_to_unreserve
```

## Files Modified
1. **`app/api/web.py`**:
   - `approve_order()` - Added stock reservation logic
   - `fulfill_order()` - Updated to release reservations
   - `reject_order()` - Added logic to release reserved stock

## Testing Checklist
- [ ] Order creation validates against available (not reserved) stock
- [ ] Approving order reserves stock and reduces available quantity
- [ ] Other users cannot order reserved stock
- [ ] Fulfilling order deducts from qty_on_hand and releases from qty_reserved
- [ ] Rejecting approved order releases reserved stock
- [ ] Rejecting pending order (never approved) doesn't affect stock
- [ ] FIFO is maintained (oldest expiry dates used first)
- [ ] Multiple orders can be approved if total doesn't exceed qty_on_hand
