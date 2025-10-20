# Stock Validation Implementation

## Problem Fixed
Users were able to order quantities that exceeded available stock (e.g., ordering 20 units when only 10 were available).

## Solution Implemented

### Backend Validation (`app/api/web.py`)
Modified the `create_order` endpoint to:
1. **Pre-validate all items** before creating the order
2. **Calculate available stock** by summing `qty_available` from all `StockLot` records for each item
3. **Return detailed error page** if any item exceeds available stock
4. **Provide clear feedback** showing which items have insufficient stock

Example validation logic:
```python
# For each item in the order
stock_lots = session.exec(
    select(StockLot).where(StockLot.item_id == item_id)
).all()

total_available = sum(lot.qty_available for lot in stock_lots)

if requested_qty > total_available:
    validation_errors.append(
        f"{item.name}: Requested {requested_qty} but only {total_available} available"
    )
```

### Frontend Enhancements (`new_order.html`)

#### 1. Stock Display in Dropdown
- Modified `/api/items` endpoint to include `available_stock` in response
- Medicine dropdown now shows: `Paracetamol - Tablet (500mg) [Stock: 10]`

#### 2. Dynamic Quantity Limits
- Quantity input shows maximum available: `Quantity (max: 10)`
- HTML5 max attribute prevents entering invalid quantities
- Auto-resets to valid value when medicine is changed

#### 3. Client-Side Validation
- Validates quantity against available stock before adding to order
- Considers items already in the current order
- Shows helpful error messages:
  - "Cannot order 15 units. Only 10 units available in stock (you already have 5 in this order)."

#### 4. Error Handling
- Gracefully displays backend error page with stock details
- Lists all items with insufficient stock
- Provides "Go Back" button to retry order

## Data Flow

### Order Creation Process
1. **User selects medicine** → Frontend shows available stock
2. **User enters quantity** → Client validates against max
3. **User adds to order** → Client checks total quantity (including existing items)
4. **User submits order** → Backend validates all items again
5. **If validation passes** → Order created, redirect to "My Orders"
6. **If validation fails** → Error page shows which items exceeded stock

## Technical Details

### Stock Calculation
Available stock = `sum(StockLot.qty_available)` where `qty_available = qty_on_hand - qty_reserved`

### API Changes
- **GET `/web/api/items`**: Now includes `available_stock` field
- **POST `/web/api/orders/create`**: Validates stock before creating order

### Files Modified
1. `app/api/web.py` (lines 510-605): Added stock validation logic
2. `app/api/web.py` (lines 1034-1055): Enhanced items endpoint with stock data
3. `app/web/templates/new_order.html`: Added client-side validation and stock display

## Benefits
✅ **Prevents data integrity issues** - No more orders for unavailable stock  
✅ **Improves user experience** - Users see available stock before ordering  
✅ **Reduces rejected orders** - Validation happens at order creation, not fulfillment  
✅ **Clear error messages** - Users know exactly what went wrong  
✅ **Double validation** - Client-side for UX + server-side for security  

## Testing Recommendations
1. Try ordering exactly available quantity (should succeed)
2. Try ordering more than available quantity (should show error)
3. Add item to order, then try adding more of same item beyond stock
4. Verify stock display updates when new stock is added
5. Test with items having zero stock (should show [Stock: 0])
