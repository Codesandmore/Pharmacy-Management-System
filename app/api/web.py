from fastapi import APIRouter, Request, Depends, HTTPException, Form, status
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from datetime import datetime, timedelta
from typing import Optional
from sqlmodel import select
import os

from ..security.auth import get_current_user, authenticate_user, create_access_token, get_password_hash
from ..security.rbac import Permission, require_permission
from ..models.user import User, UserRole
from ..db.session import get_session
from ..schemas.auth import Token


# Web-specific admin check that works with cookies
def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Require ADMIN role for web routes (cookie-based auth)"""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return current_user

# Setup templates
import sys
print(f"Current working directory: {os.getcwd()}", file=sys.stderr)

# Try to use absolute path from the module location
module_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(os.path.dirname(module_dir))
templates_dir = os.path.join(project_dir, "app", "web", "templates")

print(f"Module directory: {module_dir}", file=sys.stderr)
print(f"Project directory: {project_dir}", file=sys.stderr)
print(f"Templates directory: {templates_dir}", file=sys.stderr)
print(f"Templates directory exists: {os.path.exists(templates_dir)}", file=sys.stderr)

templates = Jinja2Templates(directory=templates_dir)

router = APIRouter(prefix="/web", tags=["web"])

# Clear debug printouts
import sys

@router.get("/", response_class=HTMLResponse)
async def root(request: Request, current_user: Optional[User] = Depends(get_current_user)):
    """Root web endpoint - redirect to appropriate page based on auth status"""
    if current_user:
        return RedirectResponse(url="/web/dashboard")
    # Default to user login page
    return RedirectResponse(url="/web/login")

# User Login Routes
@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Show user login page"""
    return templates.TemplateResponse(
        "auth/user_login.html", 
        {
            "request": request,
        }
    )

@router.post("/login")
async def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    session=Depends(get_session)
):
    """Process user login form submission"""
    try:
        user = authenticate_user(session, username, password)
        if not user:
            return templates.TemplateResponse(
                "auth/user_login.html", 
                {
                    "request": request,
                    "error": "Invalid username or password",
                },
                status_code=400
            )
        
        # Check if user is trying to login as admin here
        if user.role == UserRole.ADMIN:
            return templates.TemplateResponse(
                "auth/user_login.html", 
                {
                    "request": request,
                    "error": "Admin users must login through the admin portal",
                },
                status_code=403
            )
        
        # Create access token
        access_token_expires = timedelta(minutes=30)
        access_token = create_access_token(
            data={"sub": user.username}, expires_delta=access_token_expires
        )
        
        # Redirect to dashboard with token in cookie
        response = RedirectResponse(url="/web/dashboard", status_code=302)
        response.set_cookie(
            key="access_token",
            value=f"Bearer {access_token}",
            httponly=True,
            max_age=30*60,  # 30 minutes
            samesite="lax"
        )
        return response
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return templates.TemplateResponse(
            "auth/user_login.html", 
            {
                "request": request,
                "error": "Login failed. Please try again.",
            },
            status_code=500
        )

# Admin Login Routes
@router.get("/admin/login", response_class=HTMLResponse)
async def admin_login_page(request: Request):
    """Show admin login page"""
    return templates.TemplateResponse(
        "auth/admin_login.html", 
        {
            "request": request,
        }
    )

@router.post("/admin/login")
async def admin_login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    session=Depends(get_session)
):
    """Process admin login form submission"""
    try:
        user = authenticate_user(session, username, password)
        if not user:
            return templates.TemplateResponse(
                "auth/admin_login.html", 
                {
                    "request": request,
                    "error": "Invalid admin credentials",
                },
                status_code=400
            )
        
        # Check if user is actually an admin
        if user.role != UserRole.ADMIN:
            return templates.TemplateResponse(
                "auth/admin_login.html", 
                {
                    "request": request,
                    "error": "Access denied. Admin privileges required.",
                },
                status_code=403
            )
        
        # Create access token
        access_token_expires = timedelta(minutes=30)
        access_token = create_access_token(
            data={"sub": user.username}, expires_delta=access_token_expires
        )
        
        # Redirect to dashboard with token in cookie
        response = RedirectResponse(url="/web/dashboard", status_code=302)
        response.set_cookie(
            key="access_token",
            value=f"Bearer {access_token}",
            httponly=True,
            max_age=30*60,  # 30 minutes
            samesite="lax"
        )
        return response
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return templates.TemplateResponse(
            "auth/admin_login.html", 
            {
                "request": request,
                "error": "Login failed. Please try again.",
            },
            status_code=500
        )

# Registration Routes
@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    """Show registration page"""
    return templates.TemplateResponse(
        "auth/register.html", 
        {
            "request": request,
        }
    )

@router.post("/register")
async def register_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    session=Depends(get_session)
):
    """Process registration form submission"""
    try:
        # Validate username
        if len(username) < 3:
            return templates.TemplateResponse(
                "auth/register.html", 
                {
                    "request": request,
                    "error": "Username must be at least 3 characters long",
                },
                status_code=400
            )
        
        if not username.isalnum():
            return templates.TemplateResponse(
                "auth/register.html", 
                {
                    "request": request,
                    "error": "Username must contain only letters and numbers",
                },
                status_code=400
            )
        
        # Validate password
        if len(password) < 6:
            return templates.TemplateResponse(
                "auth/register.html", 
                {
                    "request": request,
                    "error": "Password must be at least 6 characters long",
                },
                status_code=400
            )
        
        if password != confirm_password:
            return templates.TemplateResponse(
                "auth/register.html", 
                {
                    "request": request,
                    "error": "Passwords do not match",
                },
                status_code=400
            )
        
        # Check if username already exists
        existing_user = session.exec(select(User).where(User.username == username)).first()
        if existing_user:
            return templates.TemplateResponse(
                "auth/register.html", 
                {
                    "request": request,
                    "error": "Username already taken. Please choose another.",
                },
                status_code=400
            )
        
        # Create new user with default role (not admin)
        new_user = User(
            username=username,
            password_hash=get_password_hash(password),
            role=UserRole.USER,  # Default role for new users
            is_active=True
        )
        
        session.add(new_user)
        session.commit()
        session.refresh(new_user)
        
        # Redirect to login with success message
        return templates.TemplateResponse(
            "auth/user_login.html", 
            {
                "request": request,
                "success": "Account created successfully! Please login.",
            },
            status_code=200
        )
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        session.rollback()
        return templates.TemplateResponse(
            "auth/register.html", 
            {
                "request": request,
                "error": "Registration failed. Please try again.",
            },
            status_code=500
        )

@router.get("/logout")
async def logout(request: Request):
    """Logout user and redirect to login"""
    response = RedirectResponse(url="/web/login")
    response.delete_cookie(key="access_token")
    return response

@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(
    request: Request, 
    current_user: User = Depends(get_current_user),
    session=Depends(get_session)
):
    """Show dashboard - role-based redirect"""
    from sqlmodel import select, func
    from app.models.item import Item
    from app.models.stock import StockLot
    from datetime import datetime, timedelta
    
    try:
        # Get dashboard stats
        total_items = session.exec(select(func.count(Item.id))).one()
        total_lots = session.exec(select(func.count(StockLot.id))).one()
        
        # Count items with low total stock (sum of quantities < 50)
        # For now, just use a simple count - in real app would sum quantities
        low_stock = 0  # TODO: Implement proper low stock calculation
        
        # Count expiring soon (next 30 days)
        thirty_days = datetime.now() + timedelta(days=30)
        expiring_soon = session.exec(select(func.count(StockLot.id)).where(
            StockLot.expiry_date <= thirty_days,
            StockLot.expiry_date >= datetime.now()
        )).one()
        
        stats = {
            "total_items": total_items,
            "total_lots": total_lots,
            "low_stock_items": low_stock,
            "expiring_soon": expiring_soon
        }
    except Exception as e:
        print(f"Error fetching dashboard stats: {e}")
        import traceback
        traceback.print_exc()
        stats = {
            "total_items": 0,
            "total_lots": 0,
            "low_stock_items": 0,
            "expiring_soon": 0
        }
    
    # Redirect based on user role
    if current_user.role == UserRole.ADMIN:
        # Get order stats for admin
        from app.models import Order, OrderStatus, OrderItem
        
        total_orders = session.exec(select(func.count(Order.id))).one()
        pending_orders = session.exec(
            select(func.count(Order.id)).where(Order.status == OrderStatus.PENDING)
        ).one()
        
        recent_orders = session.exec(
            select(Order).order_by(Order.created_at.desc()).limit(5)
        ).all()
        
        # Eagerly load order_items for each order
        for order in recent_orders:
            order.order_items = session.exec(
                select(OrderItem).where(OrderItem.order_id == order.id)
            ).all()
        
        # Admin dashboard with new improved template
        return templates.TemplateResponse(
            "dashboard_admin.html",
            {
                "request": request,
                "current_user": current_user,
                "stats": stats,
                "current_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "total_orders": total_orders,
                "pending_orders": pending_orders,
                "recent_orders": recent_orders
            }
        )
    else:
        # User dashboard with new improved template
        # Get recent orders for user
        from app.models import Order
        recent_orders = session.exec(
            select(Order)
            .where(Order.user_id == current_user.id)
            .order_by(Order.created_at.desc())
            .limit(5)
        ).all()
        
        pending_count = session.exec(
            select(Order)
            .where(Order.user_id == current_user.id, Order.status == "PENDING")
        ).all()
        
        return templates.TemplateResponse(
            "user_dashboard.html",
            {
                "request": request,
                "current_user": current_user,
                "stats": stats,
                "recent_orders": recent_orders,
                "pending_orders": len(pending_count)
            }
        )


# ============================================================================
# USER ROUTES - Medicine Catalog and Orders
# ============================================================================

@router.get("/catalog", response_class=HTMLResponse)
async def medicine_catalog(
    request: Request,
    current_user: User = Depends(get_current_user),
    session=Depends(get_session)
):
    """Show medicine catalog - Available to all authenticated users"""
    from app.models import Item, StockLot
    from sqlmodel import func
    
    # Get all items with their available stock (qty_on_hand - qty_reserved)
    items = session.exec(select(Item)).all()
    
    # For each item, calculate total available stock
    items_with_stock = []
    for item in items:
        # Get all stock lots for this item
        stock_lots = session.exec(
            select(StockLot).where(StockLot.item_id == item.id)
        ).all()
        
        # Calculate available stock (on_hand - reserved)
        available_stock = sum(lot.qty_on_hand - lot.qty_reserved for lot in stock_lots)
        
        items_with_stock.append({
            "item": item,
            "available_stock": int(available_stock)
        })
    
    return templates.TemplateResponse(
        "catalog.html",
        {
            "request": request,
            "current_user": current_user,
            "items": items_with_stock
        }
    )


@router.get("/orders/my", response_class=HTMLResponse)
async def my_orders(
    request: Request,
    current_user: User = Depends(get_current_user),
    session=Depends(get_session)
):
    """Show user's own orders"""
    from app.models import Order, OrderItem
    from app.models.item import Item
    from sqlmodel import select
    
    orders = session.exec(
        select(Order)
        .where(Order.user_id == current_user.id)
        .order_by(Order.created_at.desc())
    ).all()
    
    # Eagerly load order items and their related items
    for order in orders:
        order.order_items = session.exec(
            select(OrderItem).where(OrderItem.order_id == order.id)
        ).all()
        for order_item in order.order_items:
            order_item.item = session.get(Item, order_item.item_id)
    
    return templates.TemplateResponse(
        "my_orders.html",
        {
            "request": request,
            "current_user": current_user,
            "orders": orders
        }
    )


@router.get("/orders/new", response_class=HTMLResponse)
async def new_order_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    session=Depends(get_session)
):
    """Show order form"""
    from app.models import Item
    
    items = session.exec(select(Item)).all()
    
    return templates.TemplateResponse(
        "new_order.html",
        {
            "request": request,
            "current_user": current_user,
            "items": items
        }
    )


@router.post("/api/orders/create")
async def create_order(
    request: Request,
    current_user: User = Depends(get_current_user),
    session=Depends(get_session)
):
    """Create a new order"""
    from app.models import Order, OrderItem, OrderStatus
    from app.models.stock import StockLot
    from app.models.item import Item
    from sqlmodel import func
    
    form_data = await request.form()
    notes = form_data.get("notes", "")
    
    # First, validate stock availability for all items
    validation_errors = []
    for key, value in form_data.items():
        if key.startswith("quantity_") and value and int(value) > 0:
            item_id = int(key.replace("quantity_", ""))
            requested_qty = int(value)
            
            # Get item details
            item = session.get(Item, item_id)
            if not item:
                validation_errors.append(f"Item ID {item_id} not found")
                continue
            
            # Calculate available stock (sum of all available quantities across all lots)
            stock_lots = session.exec(
                select(StockLot).where(StockLot.item_id == item_id)
            ).all()
            
            total_available = sum(lot.qty_available for lot in stock_lots)
            
            if requested_qty > total_available:
                validation_errors.append(
                    f"{item.name}: Requested {requested_qty} but only {total_available} available in stock"
                )
    
    # If validation errors, return error page or redirect with message
    if validation_errors:
        error_message = "<br>".join(validation_errors)
        return HTMLResponse(
            content=f"""
            <html>
            <head>
                <title>Order Error</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 40px; }}
                    .error-box {{ 
                        background-color: #fee; 
                        border: 2px solid #c00; 
                        padding: 20px; 
                        border-radius: 5px; 
                        max-width: 600px;
                        margin: 20px auto;
                    }}
                    h1 {{ color: #c00; }}
                    .back-button {{ 
                        display: inline-block;
                        margin-top: 20px;
                        padding: 10px 20px;
                        background-color: #007bff;
                        color: white;
                        text-decoration: none;
                        border-radius: 5px;
                    }}
                    .back-button:hover {{ background-color: #0056b3; }}
                </style>
            </head>
            <body>
                <div class="error-box">
                    <h1>⚠️ Insufficient Stock</h1>
                    <p>Your order cannot be placed due to insufficient stock:</p>
                    <p>{error_message}</p>
                    <a href="/web/orders/new" class="back-button">← Go Back</a>
                </div>
            </body>
            </html>
            """,
            status_code=400
        )
    
    # Create order
    order = Order(
        user_id=current_user.id,
        status=OrderStatus.PENDING,
        notes=notes
    )
    session.add(order)
    session.commit()
    session.refresh(order)
    
    # Add order items
    for key, value in form_data.items():
        if key.startswith("quantity_") and value and int(value) > 0:
            item_id = int(key.replace("quantity_", ""))
            quantity = int(value)
            item_notes = form_data.get(f"item_notes_{item_id}", "")
            
            order_item = OrderItem(
                order_id=order.id,
                item_id=item_id,
                quantity=quantity,
                notes=item_notes
            )
            session.add(order_item)
    
    session.commit()
    
    return RedirectResponse(url="/web/orders/my", status_code=302)


# ============================================================================
# ADMIN ROUTES - Order Management
# ============================================================================

@router.get("/admin/orders", response_class=HTMLResponse)
async def admin_orders(
    request: Request,
    current_user: User = Depends(require_admin),
    session=Depends(get_session)
):
    """Show all orders for admin"""
    from app.models import Order, OrderItem
    from app.models.item import Item
    
    orders = session.exec(
        select(Order).order_by(Order.created_at.desc())
    ).all()
    
    # Eagerly load order items and their related items
    for order in orders:
        order.order_items = session.exec(
            select(OrderItem).where(OrderItem.order_id == order.id)
        ).all()
        for order_item in order.order_items:
            order_item.item = session.get(Item, order_item.item_id)
    
    return templates.TemplateResponse(
        "admin_orders.html",
        {
            "request": request,
            "current_user": current_user,
            "orders": orders
        }
    )


@router.post("/api/admin/orders/{order_id}/approve")
async def approve_order(
    order_id: int,
    current_user: User = Depends(require_admin),
    session=Depends(get_session)
):
    """Approve an order and reserve stock"""
    from app.models import Order, OrderStatus, OrderItem, StockLot
    from sqlmodel import select
    
    order = session.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Load order items
    order_items = session.exec(
        select(OrderItem).where(OrderItem.order_id == order_id)
    ).all()
    
    # Reserve stock for each item in the order using FIFO
    for order_item in order_items:
        item_id = order_item.item_id
        quantity_needed = order_item.quantity
        
        # Get available stock lots for this item (non-expired, sorted by expiry date - FIFO)
        stock_lots = session.exec(
            select(StockLot)
            .where(StockLot.item_id == item_id)
            .where(StockLot.qty_on_hand > StockLot.qty_reserved)  # Only lots with available stock
            .order_by(StockLot.expiry_date)
        ).all()
        
        remaining_quantity = quantity_needed
        
        # Reserve stock from lots using FIFO (First In First Out)
        for stock_lot in stock_lots:
            if remaining_quantity <= 0:
                break
            
            # Calculate how much we can reserve from this lot
            available_in_lot = stock_lot.qty_on_hand - stock_lot.qty_reserved
            quantity_to_reserve = min(remaining_quantity, available_in_lot)
            
            # Reserve the stock
            stock_lot.qty_reserved += quantity_to_reserve
            remaining_quantity -= quantity_to_reserve
            
            session.add(stock_lot)
        
        # If we couldn't reserve the entire quantity, log a warning
        if remaining_quantity > 0:
            print(f"Warning: Could not fully reserve stock for item {item_id}. Short by {remaining_quantity} units.")
    
    # Mark order as approved
    order.status = OrderStatus.APPROVED
    order.approved_by = current_user.id
    order.approved_at = datetime.now()
    
    session.add(order)
    session.commit()
    
    return RedirectResponse(url="/web/admin/orders", status_code=302)


@router.post("/api/admin/orders/{order_id}/reject")
async def reject_order(
    order_id: int,
    request: Request,
    current_user: User = Depends(require_admin),
    session=Depends(get_session)
):
    """Reject an order and release any reserved stock"""
    from app.models import Order, OrderStatus, OrderItem, StockLot
    from sqlmodel import select
    
    order = session.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # If order was previously approved, release reserved stock
    if order.status == OrderStatus.APPROVED:
        # Load order items
        order_items = session.exec(
            select(OrderItem).where(OrderItem.order_id == order_id)
        ).all()
        
        # Release reserved stock for each item
        for order_item in order_items:
            item_id = order_item.item_id
            quantity_to_release = order_item.quantity
            
            # Get stock lots with reserved stock (sorted by expiry date - FIFO)
            stock_lots = session.exec(
                select(StockLot)
                .where(StockLot.item_id == item_id)
                .where(StockLot.qty_reserved > 0)
                .order_by(StockLot.expiry_date)
            ).all()
            
            remaining_quantity = quantity_to_release
            
            # Release reserved stock from lots using FIFO
            for stock_lot in stock_lots:
                if remaining_quantity <= 0:
                    break
                
                # Calculate how much to release from this lot
                quantity_to_unreserve = min(remaining_quantity, stock_lot.qty_reserved)
                
                # Release the reserved stock
                stock_lot.qty_reserved -= quantity_to_unreserve
                remaining_quantity -= quantity_to_unreserve
                
                session.add(stock_lot)
    
    # Mark order as rejected
    order.status = OrderStatus.REJECTED
    order.approved_by = current_user.id
    order.approved_at = datetime.now()
    
    session.add(order)
    session.commit()
    
    return RedirectResponse(url="/web/admin/orders", status_code=302)


@router.post("/api/orders/{order_id}/cancel")
async def cancel_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    session=Depends(get_session)
):
    """Allow user to cancel their own order and release any reserved stock"""
    from app.models import Order, OrderStatus, OrderItem, StockLot
    from sqlmodel import select
    
    order = session.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Verify user owns this order
    if order.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only cancel your own orders")
    
    # Can only cancel PENDING or APPROVED orders (not FULFILLED, REJECTED, or already CANCELLED)
    if order.status not in [OrderStatus.PENDING, OrderStatus.APPROVED]:
        raise HTTPException(status_code=400, detail=f"Cannot cancel order with status: {order.status.value}")
    
    # If order was approved, release reserved stock
    if order.status == OrderStatus.APPROVED:
        # Load order items
        order_items = session.exec(
            select(OrderItem).where(OrderItem.order_id == order_id)
        ).all()
        
        # Release reserved stock for each item
        for order_item in order_items:
            item_id = order_item.item_id
            quantity_to_release = order_item.quantity
            
            # Get stock lots with reserved stock (sorted by expiry date - FIFO)
            stock_lots = session.exec(
                select(StockLot)
                .where(StockLot.item_id == item_id)
                .where(StockLot.qty_reserved > 0)
                .order_by(StockLot.expiry_date)
            ).all()
            
            remaining_quantity = quantity_to_release
            
            # Release reserved stock from lots using FIFO
            for stock_lot in stock_lots:
                if remaining_quantity <= 0:
                    break
                
                # Calculate how much to release from this lot
                quantity_to_unreserve = min(remaining_quantity, stock_lot.qty_reserved)
                
                # Release the reserved stock
                stock_lot.qty_reserved -= quantity_to_unreserve
                remaining_quantity -= quantity_to_unreserve
                
                session.add(stock_lot)
    
    # Mark order as cancelled
    order.status = OrderStatus.CANCELLED
    order.updated_at = datetime.now()
    
    session.add(order)
    session.commit()
    
    return RedirectResponse(url="/web/orders/my", status_code=302)


@router.post("/api/admin/orders/{order_id}/fulfill")
async def fulfill_order(
    order_id: int,
    current_user: User = Depends(require_admin),
    session=Depends(get_session)
):
    """Mark order as fulfilled - deduct from qty_on_hand and release reserved stock"""
    from app.models import Order, OrderStatus, OrderItem, StockLot
    from sqlmodel import select
    
    order = session.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Load order items with their item details
    order_items = session.exec(
        select(OrderItem)
        .where(OrderItem.order_id == order_id)
    ).all()
    
    # Deduct stock for each item in the order
    for order_item in order_items:
        item_id = order_item.item_id
        quantity_needed = order_item.quantity
        
        # Get stock lots for this item with reserved stock (sorted by expiry date - FIFO)
        # Priority: lots that have reserved stock (from approval)
        stock_lots = session.exec(
            select(StockLot)
            .where(StockLot.item_id == item_id)
            .where(StockLot.qty_on_hand > 0)
            .order_by(StockLot.expiry_date)
        ).all()
        
        remaining_quantity = quantity_needed
        
        # Deduct from stock lots using FIFO (First In First Out)
        for stock_lot in stock_lots:
            if remaining_quantity <= 0:
                break
                
            # Calculate how much we can take from this lot
            available_in_lot = stock_lot.qty_on_hand
            quantity_to_deduct = min(remaining_quantity, available_in_lot)
            
            # Deduct from qty_on_hand
            stock_lot.qty_on_hand -= quantity_to_deduct
            
            # Also release from reserved (if any was reserved for this order)
            if stock_lot.qty_reserved > 0:
                quantity_to_unreserve = min(quantity_to_deduct, stock_lot.qty_reserved)
                stock_lot.qty_reserved -= quantity_to_unreserve
            
            remaining_quantity -= quantity_to_deduct
            
            session.add(stock_lot)
        
        # If we couldn't fulfill the entire quantity, log a warning but still mark as fulfilled
        # (Admin has already approved, so they accept the partial fulfillment)
        if remaining_quantity > 0:
            print(f"Warning: Could not fully deduct stock for item {item_id}. Short by {remaining_quantity} units.")
    
    # Mark order as fulfilled
    order.status = OrderStatus.FULFILLED
    order.fulfilled_at = datetime.now()
    
    session.add(order)
    session.commit()
    
    return RedirectResponse(url="/web/admin/orders", status_code=302)


@router.post("/api/stock/update")
async def update_stock(
    request: Request,
    current_user: User = Depends(require_admin),
    session=Depends(get_session)
):
    """Update stock levels - ADMIN ONLY"""
    from app.models import Item, Location, StockLot
    from datetime import datetime
    
    try:
        data = await request.json()
        item_code = data.get("item_code")
        location_code = data.get("location_code")
        lot_no = data.get("lot_no")
        quantity = data.get("quantity")
        expiry_date_str = data.get("expiry_date")
        
        # Validate inputs
        if not all([item_code, location_code, lot_no, quantity is not None, expiry_date_str]):
            raise HTTPException(status_code=400, detail="All fields are required")
        
        # Find item
        item = session.exec(
            select(Item).where(Item.item_code == item_code)
        ).first()
        if not item:
            raise HTTPException(status_code=404, detail=f"Item with code {item_code} not found")
        
        # Find location
        location = session.exec(
            select(Location).where(Location.location_code == location_code)
        ).first()
        if not location:
            raise HTTPException(status_code=404, detail=f"Location with code {location_code} not found")
        
        # Parse expiry date
        expiry_date = datetime.strptime(expiry_date_str, "%Y-%m-%d").date()
        
        # Check if stock lot already exists
        existing_lot = session.exec(
            select(StockLot).where(
                StockLot.item_id == item.id,
                StockLot.location_id == location.id,
                StockLot.lot_no == lot_no
            )
        ).first()
        
        if existing_lot:
            # Update existing lot
            existing_lot.qty_on_hand = quantity
            existing_lot.expiry_date = expiry_date
            session.add(existing_lot)
            message = f"Updated stock for {item.name} (Lot: {lot_no})"
        else:
            # Create new stock lot
            new_lot = StockLot(
                item_id=item.id,
                location_id=location.id,
                lot_no=lot_no,
                expiry_date=expiry_date,
                qty_on_hand=quantity,
                qty_reserved=0
            )
            session.add(new_lot)
            message = f"Added new stock for {item.name} (Lot: {lot_no})"
        
        session.commit()
        
        return {"success": True, "message": message}
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {str(e)}")
    except Exception as e:
        print(f"Error updating stock: {e}")
        import traceback
        traceback.print_exc()
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/stock/add")
async def add_stock(
    request: Request,
    current_user: User = Depends(require_admin),
    session=Depends(get_session)
):
    """Add stock from form submission - ADMIN ONLY"""
    from app.models import Item, Location, StockLot
    from datetime import datetime
    
    try:
        form_data = await request.form()
        item_id = int(form_data.get("item_id"))
        location_id = int(form_data.get("location_id"))
        lot_no = form_data.get("lot_no")
        qty_on_hand = int(form_data.get("qty_on_hand"))
        expiry_date_str = form_data.get("expiry_date")
        
        # Validate inputs
        if not all([item_id, location_id, lot_no, qty_on_hand, expiry_date_str]):
            raise HTTPException(status_code=400, detail="All fields are required")
        
        # Find item
        item = session.get(Item, item_id)
        if not item:
            raise HTTPException(status_code=404, detail=f"Item not found")
        
        # Find location
        location = session.get(Location, location_id)
        if not location:
            raise HTTPException(status_code=404, detail=f"Location not found")
        
        # Parse expiry date
        expiry_date = datetime.strptime(expiry_date_str, "%Y-%m-%d").date()
        
        # Check if stock lot already exists
        existing_lot = session.exec(
            select(StockLot).where(
                StockLot.item_id == item.id,
                StockLot.location_id == location.id,
                StockLot.lot_no == lot_no
            )
        ).first()
        
        if existing_lot:
            # Update existing lot
            existing_lot.qty_on_hand += qty_on_hand
            existing_lot.expiry_date = expiry_date
            session.add(existing_lot)
            message = f"Updated stock for {item.name} (Lot: {lot_no})"
        else:
            # Create new stock lot
            new_lot = StockLot(
                item_id=item.id,
                location_id=location.id,
                lot_no=lot_no,
                expiry_date=expiry_date,
                qty_on_hand=qty_on_hand,
                qty_reserved=0
            )
            session.add(new_lot)
            message = f"Added new stock for {item.name} (Lot: {lot_no})"
        
        session.commit()
        
        # Redirect back to inventory search
        return RedirectResponse(url="/web/inventory/search?success=Stock added successfully", status_code=303)
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid input: {str(e)}")
    except Exception as e:
        print(f"Error adding stock: {e}")
        import traceback
        traceback.print_exc()
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# ADMIN ROUTES - Inventory Management
# ============================================================================

@router.get("/inventory/search", response_class=HTMLResponse)
async def inventory_search(
    request: Request,
    current_user: User = Depends(require_admin)  # ADMIN ONLY
):
    """Show inventory search page - ADMIN ONLY"""
    return templates.TemplateResponse(
        "inventory/search.html",
        {
            "request": request,
            "current_user": current_user,
            "items": [],  # Empty initially
            "messages": []
        }
    )

@router.get("/locations", response_class=HTMLResponse)
async def locations_page(
    request: Request,
    current_user: User = Depends(require_admin)  # ADMIN ONLY
):
    """Show locations page - ADMIN ONLY"""
    return templates.TemplateResponse(
        "locations/index.html",
        {
            "request": request,
            "current_user": current_user,
            "messages": []
        }
    )

@router.get("/prescriptions", response_class=HTMLResponse)
async def prescriptions_page(
    request: Request,
    current_user: User = Depends(get_current_user)
):
    """Show prescriptions page"""
    return templates.TemplateResponse(
        "prescriptions/index.html",
        {
            "request": request,
            "current_user": current_user,
            "messages": []
        }
    )

# API endpoints for HTMX
@router.get("/api/dashboard-stats")
async def api_dashboard_stats(
    current_user: User = Depends(get_current_user),
    session=Depends(get_session)
):
    """Get dashboard statistics"""
    from sqlmodel import select, func
    from app.models.item import Item
    from app.models.stock import StockLot
    from datetime import datetime, timedelta
    
    try:
        # Count total items
        total_items = session.exec(select(func.count(Item.id))).one()
        
        # Count total stock lots
        total_lots = session.exec(select(func.count(StockLot.id))).one()
        
        # Count low stock items - for now just 0
        low_stock = 0
        
        # Count expiring soon (next 30 days)
        thirty_days_from_now = datetime.now() + timedelta(days=30)
        expiring_soon = session.exec(select(func.count(StockLot.id)).where(
            StockLot.expiry_date <= thirty_days_from_now,
            StockLot.expiry_date >= datetime.now()
        )).one()
        
    except Exception as e:
        print(f"Error fetching dashboard stats: {e}")
        import traceback
        traceback.print_exc()
        total_items = 0
        total_lots = 0
        low_stock = 0
        expiring_soon = 0
    
    # Return HTML fragments for HTMX to swap in
    html = f"""
    <span id="total-items">{total_items}</span>
    <span id="total-lots">{total_lots}</span>
    <span id="low-stock-items">{low_stock}</span>
    <span id="expiring-soon">{expiring_soon}</span>
    """
    return HTMLResponse(html)


# Simple JSON endpoints to populate client-side dropdowns
@router.get("/api/items")
async def api_items(current_user: User = Depends(get_current_user), session=Depends(get_session)):
    """Return list of items for dropdowns with available stock"""
    from sqlmodel import select
    from app.models.item import Item
    from app.models.stock import StockLot

    items = session.exec(select(Item).order_by(Item.name)).all()
    result = []
    for it in items:
        # Calculate available stock for this item
        stock_lots = session.exec(
            select(StockLot).where(StockLot.item_id == it.id)
        ).all()
        available_stock = sum(lot.qty_available for lot in stock_lots)
        
        result.append({
            "id": it.id,
            "item_code": it.item_code,
            "name": it.name,
            "form": it.form,
            "strength": it.strength,
            "available_stock": available_stock
        })
    return JSONResponse(result)


@router.get("/api/locations")
async def api_locations(current_user: User = Depends(get_current_user), session=Depends(get_session)):
    """Return list of locations for dropdowns"""
    from sqlmodel import select
    from app.models.location import Location

    locs = session.exec(select(Location).order_by(Location.location_code)).all()
    result = [{
        "id": l.id,
        "location_code": l.location_code
    } for l in locs]
    return JSONResponse(result)

@router.get("/api/stock/by-location")
async def api_stock_by_location(current_user: User = Depends(get_current_user), session=Depends(get_session)):
    """Return stock organized by location"""
    from sqlmodel import select
    from app.models.stock import StockLot
    from app.models.location import Location
    from app.models.item import Item
    from collections import defaultdict

    # Get all stock lots with their locations and items
    statement = (
        select(StockLot, Location, Item)
        .join(Location, StockLot.location_id == Location.id)
        .join(Item, StockLot.item_id == Item.id)
    )
    results = session.exec(statement).all()

    # Organize by location
    location_data = defaultdict(lambda: {
        'location_code': '',
        'items': [],
        'total_quantity': 0,
        'item_count': 0
    })

    for stock_lot, location, item in results:
        loc_code = location.location_code
        available = stock_lot.qty_on_hand - stock_lot.qty_reserved

        if not location_data[loc_code]['location_code']:
            location_data[loc_code]['location_code'] = loc_code

        location_data[loc_code]['items'].append({
            'item_name': item.name,
            'item_code': item.item_code,
            'lot_no': stock_lot.lot_no,
            'quantity': stock_lot.qty_on_hand,
            'reserved': stock_lot.qty_reserved,
            'available': available,
            'expiry_date': str(stock_lot.expiry_date) if stock_lot.expiry_date else None
        })
        location_data[loc_code]['total_quantity'] += stock_lot.qty_on_hand

    # Convert to list and calculate item counts
    locations_list = []
    for loc_code, data in location_data.items():
        data['item_count'] = len(data['items'])
        locations_list.append(data)

    # Sort by location code
    locations_list.sort(key=lambda x: x['location_code'])

    return JSONResponse({'locations': locations_list})

@router.get("/api/recent-activity")
async def api_recent_activity(
    current_user: User = Depends(get_current_user),
    session=Depends(get_session)
):
    """Get recent activity for dashboard"""
    from sqlmodel import select
    from app.models.audit import AuditLog
    from datetime import datetime
    
    try:
        # Get last 10 audit log entries
        stmt = select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(10)
        activities = session.exec(stmt).all()
        
        if not activities:
            return HTMLResponse("""
                <div class="activity-item" style="text-align: center; color: #000000;">
                    <p>No recent activity to display</p>
                </div>
            """)
        
        html = ""
        for activity in activities:
            # Calculate time ago
            time_diff = datetime.utcnow() - activity.timestamp
            if time_diff.seconds < 60:
                time_ago = "Just now"
            elif time_diff.seconds < 3600:
                time_ago = f"{time_diff.seconds // 60} minutes ago"
            elif time_diff.seconds < 86400:
                time_ago = f"{time_diff.seconds // 3600} hours ago"
            else:
                time_ago = f"{time_diff.days} days ago"
            
            html += f"""
            <article class="activity-item">
                <small style="color: #000000;">{time_ago}</small>
                <p style="margin: 0.25rem 0 0 0;"><strong>{activity.user_id}</strong> - {activity.action}</p>
                <small style="color: #000000;">{activity.details or ''}</small>
            </article>
            """
            
    except Exception as e:
        print(f"Error fetching recent activity: {e}")
        html = """
        <div class="activity-item" style="text-align: center; color: #000000;">
            <p>No activity data available</p>
        </div>
        """
    
    return HTMLResponse(html)

@router.get("/api/alerts")
async def api_alerts(
    current_user: User = Depends(get_current_user),
    session=Depends(get_session)
):
    """Get system alerts"""
    from sqlmodel import select, func
    from app.models.item import Item
    from app.models.stock import StockLot
    from datetime import datetime, timedelta
    
    alerts_html = ""
    
    try:
        # Check for expiring items (next 30 days)
        thirty_days_from_now = datetime.now() + timedelta(days=30)
        expiring_count = session.exec(select(func.count(StockLot.id)).where(
            StockLot.expiry_date <= thirty_days_from_now,
            StockLot.expiry_date >= datetime.now()
        )).one()
        
        if expiring_count > 0:
            alerts_html += f"""
            <article class="alert-item danger">
                <strong>⏰ Expiry Alert</strong>
                <p style="margin: 0.25rem 0 0 0; font-size: 0.875rem;">
                    {expiring_count} item(s) expiring within 30 days
                </p>
            </article>
            """
        
        # Check for expired items
        expired_count = session.exec(select(func.count(StockLot.id)).where(
            StockLot.expiry_date < datetime.now()
        )).one()
        
        if expired_count > 0:
            alerts_html += f"""
            <article class="alert-item critical">
                <strong>🚨 Expired Items</strong>
                <p style="margin: 0.25rem 0 0 0; font-size: 0.875rem;">
                    {expired_count} item(s) have expired and need removal
                </p>
            </article>
            """
        
        if not alerts_html:
            alerts_html = """
            <article class="alert-item info">
                <strong>✅ All Good</strong>
                <p style="margin: 0.25rem 0 0 0; font-size: 0.875rem;">
                    No alerts at this time
                </p>
            </article>
            """
            
    except Exception as e:
        print(f"Error fetching alerts: {e}")
        import traceback
        traceback.print_exc()
        alerts_html = """
        <article class="alert-item info">
            <strong>ℹ️ No Data</strong>
            <p style="margin: 0.25rem 0 0 0; font-size: 0.875rem;">
                Unable to fetch alerts at this time
            </p>
        </article>
        """
    
    return HTMLResponse(alerts_html)

@router.get("/api/locations/browser")
async def api_locations_browser(
    current_user: User = Depends(require_admin),  # ADMIN ONLY
    session=Depends(get_session)
):
    """Get location browser data - ADMIN ONLY"""
    from sqlmodel import select
    from app.models.location import Location
    
    try:
        locations = session.exec(select(Location).limit(20)).all()
        
        if not locations:
            return HTMLResponse("""
                <div style="text-align: center; padding: 2rem; color: #000000;">
                    <p>No locations found. Create some locations to get started.</p>
                </div>
            """)
        
        html = '<div style="display: grid; gap: 0.5rem;">'
        for loc in locations:
            html += f"""
            <div style="padding: 0.75rem; background: #f9fafb; border-radius: 8px; border-left: 3px solid #3b82f6;">
                <strong>{loc.location_code}</strong>
            </div>
            """
        html += '</div>'
        
        return HTMLResponse(html)
    except Exception as e:
        print(f"Error fetching locations: {e}")
        return HTMLResponse("<p>Error loading locations</p>")

@router.get("/api/locations/stats/total")
async def api_locations_stats_total(
    current_user: User = Depends(require_admin),  # ADMIN ONLY
    session=Depends(get_session)
):
    """Get total locations count - ADMIN ONLY"""
    from sqlmodel import select, func
    from app.models.location import Location
    
    try:
        total = session.exec(select(func.count(Location.id))).one()
        return HTMLResponse(f'<span style="font-size: 2rem; font-weight: bold;">{total}</span>')
    except Exception as e:
        print(f"Error: {e}")
        return HTMLResponse('<span>0</span>')

@router.get("/api/locations/stats/occupied")
async def api_locations_stats_occupied(
    current_user: User = Depends(require_admin),  # ADMIN ONLY
    session=Depends(get_session)
):
    """Get occupied locations count - ADMIN ONLY"""
    from sqlmodel import select, func
    from app.models.stock import StockLot
    
    try:
        # Count distinct location_ids that have stock
        occupied = session.exec(
            select(func.count(func.distinct(StockLot.location_id)))
        ).one()
        return HTMLResponse(f'<span style="font-size: 2rem; font-weight: bold; color: #10b981;">{occupied}</span>')
    except Exception as e:
        print(f"Error: {e}")
        return HTMLResponse('<span>0</span>')

@router.get("/api/locations/stats/empty")
async def api_locations_stats_empty(
    current_user: User = Depends(require_admin),  # ADMIN ONLY
    session=Depends(get_session)
):
    """Get empty locations count - ADMIN ONLY"""
    from sqlmodel import select, func
    from app.models.location import Location
    from app.models.stock import StockLot
    
    try:
        total = session.exec(select(func.count(Location.id))).one()
        occupied = session.exec(
            select(func.count(func.distinct(StockLot.location_id)))
        ).one()
        empty = total - occupied
        return HTMLResponse(f'<span style="font-size: 2rem; font-weight: bold; color: #f59e0b;">{empty}</span>')
    except Exception as e:
        print(f"Error: {e}")
        return HTMLResponse('<span>0</span>')

@router.get("/api/locations/stats/utilization")
async def api_locations_stats_utilization(
    current_user: User = Depends(require_admin),  # ADMIN ONLY
    session=Depends(get_session)
):
    """Get location utilization percentage - ADMIN ONLY"""
    from sqlmodel import select, func
    from app.models.location import Location
    from app.models.stock import StockLot
    
    try:
        total = session.exec(select(func.count(Location.id))).one()
        if total == 0:
            return HTMLResponse('<span style="font-size: 2rem; font-weight: bold;">0%</span>')
        
        occupied = session.exec(
            select(func.count(func.distinct(StockLot.location_id)))
        ).one()
        utilization = round((occupied / total) * 100, 1)
        
        # Color based on utilization
        if utilization >= 80:
            color = "#ef4444"  # red
        elif utilization >= 60:
            color = "#f59e0b"  # orange
        else:
            color = "#10b981"  # green
            
        return HTMLResponse(f'<span style="font-size: 2rem; font-weight: bold; color: {color};">{utilization}%</span>')
    except Exception as e:
        print(f"Error: {e}")
        return HTMLResponse('<span>0%</span>')

@router.get("/api/prescriptions/stats/pending")
async def api_prescriptions_stats_pending(
    current_user: User = Depends(get_current_user),
    session=Depends(get_session)
):
    """Get pending prescriptions count"""
    from sqlmodel import select, func
    from app.models.prescription import Prescription
    
    try:
        pending = session.exec(
            select(func.count(Prescription.id)).where(Prescription.status == "PENDING")
        ).one()
        return HTMLResponse(f'<span style="font-size: 2rem; font-weight: bold; color: #f59e0b;">{pending}</span>')
    except Exception as e:
        print(f"Error: {e}")
        return HTMLResponse('<span>0</span>')

@router.get("/api/prescriptions/stats/in-progress")
async def api_prescriptions_stats_in_progress(
    current_user: User = Depends(get_current_user),
    session=Depends(get_session)
):
    """Get in-progress prescriptions count"""
    from sqlmodel import select, func
    from app.models.prescription import Prescription
    
    try:
        in_progress = session.exec(
            select(func.count(Prescription.id)).where(Prescription.status == "IN_PROGRESS")
        ).one()
        return HTMLResponse(f'<span style="font-size: 2rem; font-weight: bold; color: #3b82f6;">{in_progress}</span>')
    except Exception as e:
        print(f"Error: {e}")
        return HTMLResponse('<span>0</span>')

@router.get("/api/prescriptions/stats/ready")
async def api_prescriptions_stats_ready(
    current_user: User = Depends(get_current_user),
    session=Depends(get_session)
):
    """Get ready prescriptions count"""
    from sqlmodel import select, func
    from app.models.prescription import Prescription
    
    try:
        ready = session.exec(
            select(func.count(Prescription.id)).where(Prescription.status == "READY")
        ).one()
        return HTMLResponse(f'<span style="font-size: 2rem; font-weight: bold; color: #10b981;">{ready}</span>')
    except Exception as e:
        print(f"Error: {e}")
        return HTMLResponse('<span>0</span>')

@router.get("/api/prescriptions/stats/today")
async def api_prescriptions_stats_today(
    current_user: User = Depends(get_current_user),
    session=Depends(get_session)
):
    """Get today's prescriptions count"""
    from sqlmodel import select, func
    from app.models.prescription import Prescription
    from datetime import datetime, date
    
    try:
        today = date.today()
        count = session.exec(
            select(func.count(Prescription.id)).where(
                func.date(Prescription.created_at) == today
            )
        ).one()
        return HTMLResponse(f'<span style="font-size: 2rem; font-weight: bold;">{count}</span>')
    except Exception as e:
        print(f"Error: {e}")
        return HTMLResponse('<span>0</span>')

@router.get("/api/prescriptions/search")
async def api_prescriptions_search(
    current_user: User = Depends(get_current_user),
    session=Depends(get_session),
    q: str = ""
):
    """Search prescriptions"""
    from sqlmodel import select
    from app.models.prescription import Prescription
    
    try:
        if not q:
            prescriptions = session.exec(
                select(Prescription).order_by(Prescription.created_at.desc()).limit(10)
            ).all()
        else:
            prescriptions = session.exec(
                select(Prescription).where(
                    Prescription.prescription_number.contains(q)
                ).order_by(Prescription.created_at.desc()).limit(10)
            ).all()
        
        if not prescriptions:
            return HTMLResponse("""
                <div style="text-align: center; padding: 2rem; color: #000000;">
                    <p>No prescriptions found.</p>
                </div>
            """)
        
        html = '<div style="display: grid; gap: 0.75rem;">'
        for rx in prescriptions:
            status_colors = {
                "PENDING": "#f59e0b",
                "IN_PROGRESS": "#3b82f6", 
                "READY": "#10b981",
                "COMPLETED": "#6b7280",
                "CANCELLED": "#ef4444"
            }
            color = status_colors.get(rx.status, "#6b7280")
            
            html += f"""
            <div style="padding: 1rem; background: #f9fafb; border-radius: 8px; border-left: 4px solid {color};">
                <div style="display: flex; justify-content: space-between; align-items: start;">
                    <div>
                        <strong style="font-size: 1.1rem;">Rx #{rx.prescription_number}</strong>
                        <p style="margin: 0.25rem 0; color: #000000;">Patient: {rx.patient_name or 'N/A'}</p>
                        <p style="margin: 0.25rem 0; color: #000000; font-size: 0.875rem;">
                            {rx.created_at.strftime('%Y-%m-%d %H:%M') if rx.created_at else 'N/A'}
                        </p>
                    </div>
                    <span style="padding: 0.25rem 0.75rem; background: {color}; color: white; border-radius: 9999px; font-size: 0.75rem; font-weight: 600;">
                        {rx.status}
                    </span>
                </div>
            </div>
            """
        html += '</div>'
        
        return HTMLResponse(html)
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return HTMLResponse("<p>Error loading prescriptions</p>")

@router.get("/api/prescriptions/new")
async def api_prescriptions_new(
    current_user: User = Depends(get_current_user)
):
    """Get new prescription form"""
    html = """
    <div style="padding: 2rem; background: white; border-radius: 8px;">
        <h3 style="margin-top: 0;">New Prescription</h3>
        <form hx-post="/web/api/prescriptions/create" hx-target="#prescription-list">
            <div style="margin-bottom: 1rem;">
                <label for="patient-name">Patient Name</label>
                <input type="text" id="patient-name" name="patient_name" required style="width: 100%; padding: 0.5rem;">
            </div>
            <div style="margin-bottom: 1rem;">
                <label for="prescriber">Prescriber</label>
                <input type="text" id="prescriber" name="prescriber" required style="width: 100%; padding: 0.5rem;">
            </div>
            <button type="submit" style="background: #3b82f6; color: white; padding: 0.5rem 1.5rem; border: none; border-radius: 4px; cursor: pointer;">
                Create Prescription
            </button>
            <button type="button" onclick="this.closest('div[style*=padding]').remove()" style="background: #6b7280; color: white; padding: 0.5rem 1.5rem; border: none; border-radius: 4px; cursor: pointer; margin-left: 0.5rem;">
                Cancel
            </button>
        </form>
    </div>
    """
    return HTMLResponse(html)

@router.post("/api/locations/encode")
async def api_locations_encode(
    request: Request,
    current_user: User = Depends(require_admin)  # ADMIN ONLY
):
    """Encode location to location code - ADMIN ONLY"""
    from app.encoding.location_code import encode_location
    
    try:
        form = await request.form()
        cabinet = form.get("cabinet", "")
        drawer = form.get("drawer", "")
        box = form.get("box", "")
        
        if not cabinet or not drawer or not box:
            return JSONResponse({
                "success": False,
                "error": "All fields are required"
            }, status_code=400)
        
        location_code = encode_location(cabinet, drawer, box)
        
        return JSONResponse({
            "success": True,
            "location_code": location_code
        })
    except Exception as e:
        print(f"Error encoding location: {e}")
        import traceback
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "error": str(e)
        }, status_code=400)

@router.post("/api/locations/decode")
async def api_locations_decode(
    request: Request,
    current_user: User = Depends(require_admin)  # ADMIN ONLY
):
    """Decode location code - ADMIN ONLY"""
    from app.encoding.location_code import decode_location
    
    try:
        form = await request.form()
        location_code = form.get("location_code", "").strip()
        
        if not location_code:
            return JSONResponse({
                "success": False,
                "error": "Location code is required"
            }, status_code=400)
        
        cabinet, drawer, box = decode_location(location_code)
        
        return JSONResponse({
            "success": True,
            "cabinet": cabinet,
            "drawer": drawer,
            "box": box
        })
    except Exception as e:
        print(f"Error decoding location: {e}")
        return JSONResponse({
            "success": False,
            "error": str(e)
        }, status_code=400)

@router.post("/api/locations/validate")
async def api_locations_validate(
    request: Request,
    current_user: User = Depends(require_admin)  # ADMIN ONLY
):
    """Validate location code - ADMIN ONLY"""
    from app.encoding.location_code import is_valid_location_code
    
    try:
        form = await request.form()
        location_code = form.get("location_code", "").strip()
        
        if not location_code:
            return HTMLResponse("""
                <div style="padding: 1rem; background: #fef2f2; color: #991b1b; border-radius: 4px; margin-top: 1rem;">
                    ⚠️ Location code is required
                </div>
            """)
        
        is_valid = is_valid_location_code(location_code)
        
        if is_valid:
            return HTMLResponse(f"""
                <div style="padding: 1rem; background: #f0fdf4; color: #166534; border-radius: 4px; margin-top: 1rem;">
                    ✅ Valid location code: <strong>{location_code}</strong>
                </div>
            """)
        else:
            return HTMLResponse(f"""
                <div style="padding: 1rem; background: #fef2f2; color: #991b1b; border-radius: 4px; margin-top: 1rem;">
                    ❌ Invalid location code: <strong>{location_code}</strong>
                </div>
            """)
    except Exception as e:
        print(f"Error validating location: {e}")
        return HTMLResponse(f"""
            <div style="padding: 1rem; background: #fef2f2; color: #991b1b; border-radius: 4px; margin-top: 1rem;">
                ⚠️ Error: {str(e)}
            </div>
        """)

@router.get("/api/stock/search")
async def api_stock_search(
    current_user: User = Depends(require_admin),  # ADMIN ONLY
    session=Depends(get_session),
    q: str = "",
    sort: str = ""
):
    """Search stock/inventory items - ADMIN ONLY"""
    from sqlmodel import select, func
    from app.models.item import Item
    from app.models.stock import StockLot
    
    try:
        # Get items based on search
        if not q:
            items = session.exec(select(Item).limit(50)).all()
        else:
            items = session.exec(
                select(Item).where(
                    (Item.name.contains(q)) | 
                    (Item.item_code.contains(q))
                ).limit(50)
            ).all()
        
        if not items:
            return HTMLResponse("""
                <div style="text-align: center; padding: 3rem; color: #000000;">
                    <p style="font-size: 1.2rem;">No items found</p>
                    <p>Try a different search term</p>
                </div>
            """)
        
        # Calculate stock for each item and prepare for sorting
        items_with_stock = []
        for item in items:
            total_stock = session.exec(
                select(func.sum(StockLot.qty_on_hand)).where(StockLot.item_id == item.id)
            ).first() or 0
            
            total_reserved = session.exec(
                select(func.sum(StockLot.qty_reserved)).where(StockLot.item_id == item.id)
            ).first() or 0
            
            available = total_stock - total_reserved
            items_with_stock.append({
                'item': item,
                'total_stock': total_stock,
                'total_reserved': total_reserved,
                'available': available
            })
        
        # Sort based on sort parameter
        if sort == "stock_high":
            items_with_stock.sort(key=lambda x: x['total_stock'], reverse=True)
        elif sort == "stock_low":
            items_with_stock.sort(key=lambda x: x['total_stock'])
        elif sort == "low_stock_first":
            items_with_stock.sort(key=lambda x: (x['available'] > 10, x['available']))
        elif sort == "out_of_stock_first":
            items_with_stock.sort(key=lambda x: (x['available'] > 0, x['available']))
        else:  # Default: alphabetical by name
            items_with_stock.sort(key=lambda x: x['item'].name)
        
        html = '<div style="display: grid; gap: 1rem;">'
        for data in items_with_stock:
            item = data['item']
            total_stock = data['total_stock']
            total_reserved = data['total_reserved']
            available = data['available']
            
            # Stock status badge
            if available <= 0:
                status_badge = '<span style="background: #fef2f2; color: #dc2626; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.75rem; font-weight: 600;">OUT OF STOCK</span>'
            elif available <= 10:
                status_badge = '<span style="background: #fef3c7; color: #d97706; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.75rem; font-weight: 600;">LOW STOCK</span>'
            else:
                status_badge = '<span style="background: #d1fae5; color: #059669; padding: 0.25rem 0.75rem; border-radius: 9999px; font-size: 0.75rem; font-weight: 600;">IN STOCK</span>'
            
            html += f"""
            <div style="padding: 1rem; background: white; border: 1px solid #e5e7eb; border-radius: 8px;">
                <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 0.75rem;">
                    <div>
                        <h3 style="margin: 0 0 0.5rem 0;">{item.name}</h3>
                        <p style="margin: 0; color: #000000; font-size: 0.875rem;">
                            Code: <strong>{item.item_code}</strong> | 
                            Form: {item.form or 'N/A'} | 
                            Strength: {item.strength or 'N/A'}
                        </p>
                    </div>
                    {status_badge}
                </div>
                <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; padding: 0.75rem; background: #f9fafb; border-radius: 4px; margin-bottom: 0.75rem;">
                    <div>
                        <p style="margin: 0; color: #000000; font-size: 0.75rem;">Total Stock</p>
                        <p style="margin: 0.25rem 0 0 0; font-size: 1.5rem; font-weight: bold; color: #111827;">{total_stock}</p>
                    </div>
                    <div>
                        <p style="margin: 0; color: #000000; font-size: 0.75rem;">Reserved</p>
                        <p style="margin: 0.25rem 0 0 0; font-size: 1.5rem; font-weight: bold; color: #f59e0b;">{total_reserved}</p>
                    </div>
                    <div>
                        <p style="margin: 0; color: #000000; font-size: 0.75rem;">Available</p>
                        <p style="margin: 0.25rem 0 0 0; font-size: 1.5rem; font-weight: bold; color: #10b981;">{available}</p>
                    </div>
                </div>
                <div style="display: flex; gap: 0.5rem;">
                    <button 
                        onclick="viewDetails({item.id})"
                        style="padding: 0.5rem 1rem; background: #3b82f6; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 0.875rem;">
                        View Details
                    </button>
                    <button 
                        onclick="adjustStock({item.id})"
                        style="padding: 0.5rem 1rem; background: #10b981; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 0.875rem;">
                        Adjust Stock
                    </button>
                </div>
            </div>
            """
        html += '</div>'
        
        return HTMLResponse(html)
    except Exception as e:
        print(f"Error searching stock: {e}")
        import traceback
        traceback.print_exc()
        return HTMLResponse("<p>Error loading stock items</p>")

@router.get("/api/stock/{item_id}/details")
async def api_stock_details(
    item_id: int,
    current_user: User = Depends(require_admin),  # ADMIN ONLY
    session=Depends(get_session)
):
    """Get stock item details - ADMIN ONLY"""
    from sqlmodel import select
    from app.models.item import Item
    from app.models.stock import StockLot
    
    try:
        item = session.get(Item, item_id)
        if not item:
            return HTMLResponse("<p>Item not found</p>")
        
        # Get all stock lots for this item
        lots = session.exec(
            select(StockLot).where(StockLot.item_id == item_id)
        ).all()
        
        html = f"""
        <div style="padding: 2rem; background: white; border-radius: 8px; border: 1px solid #e5e7eb;">
            <h2 style="margin-top: 0;">{item.name}</h2>
            <div style="display: grid; gap: 0.5rem; margin-bottom: 1.5rem;">
                <p><strong>Item Code:</strong> {item.item_code}</p>
                <p><strong>Form:</strong> {item.form or 'N/A'}</p>
                <p><strong>Strength:</strong> {item.strength or 'N/A'}</p>
                <p><strong>Unit:</strong> {item.unit or 'N/A'}</p>
                <p><strong>Controlled:</strong> {'Yes' if item.is_controlled else 'No'}</p>
            </div>
            
            <h3>Stock Lots ({len(lots)})</h3>
            <div style="display: grid; gap: 0.75rem;">
        """
        
        if lots:
            for lot in lots:
                html += f"""
                <div style="padding: 1rem; background: #f9fafb; border-radius: 4px; border-left: 3px solid #3b82f6;">
                    <p style="margin: 0;"><strong>Lot Number:</strong> {lot.lot_no}</p>
                    <p style="margin: 0.25rem 0;"><strong>On Hand:</strong> {lot.qty_on_hand}</p>
                    <p style="margin: 0.25rem 0;"><strong>Reserved:</strong> {lot.qty_reserved}</p>
                    <p style="margin: 0.25rem 0;"><strong>Available:</strong> {lot.qty_on_hand - lot.qty_reserved}</p>
                    <p style="margin: 0.25rem 0;"><strong>Expiry:</strong> {lot.expiry_date.strftime('%Y-%m-%d') if lot.expiry_date else 'N/A'}</p>
                </div>
                """
        else:
            html += '<p style="color: #000000; text-align: center;">No stock lots available</p>'
        
        html += """
            </div>
            <button onclick="this.closest('div[style*=padding]').innerHTML=''" 
                    style="margin-top: 1.5rem; padding: 0.5rem 1.5rem; background: #6b7280; color: white; border: none; border-radius: 4px; cursor: pointer;">
                Close
            </button>
        </div>
        """
        
        return HTMLResponse(html)
    except Exception as e:
        print(f"Error getting stock details: {e}")
        import traceback
        traceback.print_exc()
        return HTMLResponse("<p>Error loading stock details</p>")

@router.get("/api/stock/{item_id}/adjust")
async def api_stock_adjust(
    item_id: int,
    current_user: User = Depends(require_admin),  # ADMIN ONLY
    session=Depends(get_session)
):
    """Get stock adjustment form - ADMIN ONLY"""
    from app.models.item import Item
    from app.models.location import Location
    from sqlmodel import select
    
    try:
        item = session.get(Item, item_id)
        if not item:
            return HTMLResponse("<p>Item not found</p>")
        
        # Get all locations
        locations = session.exec(select(Location)).all()
        location_options = "".join([
            f'<option value="{loc.id}">{loc.location_code}</option>' 
            for loc in locations
        ])
        
        html = f"""
        <div style="padding: 2rem; background: white; border-radius: 8px; border: 1px solid #e5e7eb;">
            <h2 style="margin-top: 0;">Adjust Stock: {item.name}</h2>
            <p style="color: #000000; margin-bottom: 1.5rem;">Item Code: {item.item_code}</p>
            
            <form method="POST" action="/web/api/stock/add">
                <input type="hidden" name="item_id" value="{item.id}">
                
                <div style="margin-bottom: 1rem;">
                    <label for="location-select" style="display: block; margin-bottom: 0.5rem; font-weight: 500; color: #000000;">Location</label>
                    <select id="location-select" name="location_id" required 
                           style="width: 100%; padding: 0.5rem; border: 1px solid #d1d5db; border-radius: 4px; color: #000000; background-color: white; min-height: 38px;">
                        <option value="">Select Location...</option>
                        {location_options}
                    </select>
                </div>
                
                <div style="margin-bottom: 1rem;">
                    <label for="lot-number" style="display: block; margin-bottom: 0.5rem; font-weight: 500; color: #000000;">Lot Number</label>
                    <input type="text" id="lot-number" name="lot_no" required 
                           style="width: 100%; padding: 0.5rem; border: 1px solid #d1d5db; border-radius: 4px; color: #000000; background-color: white; min-height: 38px;">
                </div>
                
                <div style="margin-bottom: 1rem;">
                    <label for="quantity" style="display: block; margin-bottom: 0.5rem; font-weight: 500; color: #000000;">Quantity</label>
                    <input type="number" id="quantity" name="qty_on_hand" required min="1"
                           style="width: 100%; padding: 0.5rem; border: 1px solid #d1d5db; border-radius: 4px; color: #000000; background-color: white; min-height: 38px;">
                </div>
                
                <div style="margin-bottom: 1.5rem;">
                    <label for="expiry-date" style="display: block; margin-bottom: 0.5rem; font-weight: 500; color: #000000;">Expiry Date</label>
                    <input type="date" id="expiry-date" name="expiry_date" required
                           style="width: 100%; padding: 0.5rem; border: 1px solid #d1d5db; border-radius: 4px; color: #000000; background-color: white; min-height: 38px;"
                           onclick="this.showPicker()">
                </div>
                
                <div style="display: flex; gap: 0.5rem;">
                    <button type="submit" 
                            style="padding: 0.5rem 1.5rem; background: #10b981; color: white; border: none; border-radius: 4px; cursor: pointer;">
                        Add Stock
                    </button>
                    <a href="/web/inventory/search"
                       style="padding: 0.5rem 1.5rem; background: #6b7280; color: white; border: none; border-radius: 4px; cursor: pointer; text-decoration: none; display: inline-block;">
                        Cancel
                    </a>
                </div>
            </form>
        </div>
        """
        
        return HTMLResponse(html)
    except Exception as e:
        print(f"Error getting adjust form: {e}")
        import traceback
        traceback.print_exc()
        return HTMLResponse("<p>Error loading adjustment form</p>")

# Note: Exception handlers should be added to the main FastAPI app, not the router
# These will be added in main.py instead
