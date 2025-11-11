// Main JavaScript functionality
document.addEventListener('DOMContentLoaded', function() {
    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });

    // Real-time inventory updates
    const inventoryInputs = document.querySelectorAll('.inventory-quantity');
    inventoryInputs.forEach(input => {
        input.addEventListener('change', function() {
            const productId = this.dataset.productId;
            const newQuantity = this.value;
            
            fetch('/api/inventory/update', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    product_id: productId,
                    quantity: newQuantity
                })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showToast('Inventory updated successfully', 'success');
                } else {
                    showToast('Error updating inventory', 'error');
                }
            })
            .catch(error => {
                console.error('Error:', error);
                showToast('Error updating inventory', 'error');
            });
        });
    });
});

// Toast notification function
function showToast(message, type = 'info') {
    const toastContainer = document.getElementById('toast-container') || createToastContainer();
    
    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type === 'error' ? 'danger' : type} border-0`;
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">${message}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    
    toastContainer.appendChild(toast);
    const bsToast = new bootstrap.Toast(toast);
    bsToast.show();
    
    toast.addEventListener('hidden.bs.toast', () => {
        toast.remove();
    });
}

function createToastContainer() {
    const container = document.createElement('div');
    container.id = 'toast-container';
    container.className = 'toast-container position-fixed top-0 end-0 p-3';
    container.style.zIndex = '9999';
    document.body.appendChild(container);
    return container;
}

// Order creation functionality
function addProductToOrder(productId, productName, price) {
    const orderItems = document.getElementById('order-items');
    const existingItem = document.querySelector(`[data-product-id="${productId}"]`);
    
    if (existingItem) {
        const quantityInput = existingItem.querySelector('.item-quantity');
        quantityInput.value = parseInt(quantityInput.value) + 1;
        updateOrderItemTotal(existingItem);
    } else {
        const itemHtml = `
            <tr data-product-id="${productId}">
                <td>${productName}</td>
                <td>
                    <input type="number" class="form-control form-control-sm item-quantity" value="1" min="1" style="width: 80px;">
                </td>
                <td class="item-price">$${price.toFixed(2)}</td>
                <td class="item-total">$${price.toFixed(2)}</td>
                <td>
                    <button type="button" class="btn btn-sm btn-danger remove-item">
                        <i class="fas fa-times"></i>
                    </button>
                </td>
            </tr>
        `;
        orderItems.insertAdjacentHTML('beforeend', itemHtml);
        
        const newRow = orderItems.lastElementChild;
        newRow.querySelector('.item-quantity').addEventListener('change', function() {
            updateOrderItemTotal(newRow);
        });
        
        newRow.querySelector('.remove-item').addEventListener('click', function() {
            newRow.remove();
            updateOrderTotal();
        });
    }
    
    updateOrderTotal();
}

function updateOrderItemTotal(row) {
    const quantity = parseInt(row.querySelector('.item-quantity').value);
    const price = parseFloat(row.querySelector('.item-price').textContent.replace('$', ''));
    const total = quantity * price;
    row.querySelector('.item-total').textContent = `$${total.toFixed(2)}`;
    updateOrderTotal();
}

function updateOrderTotal() {
    let total = 0;
    document.querySelectorAll('#order-items tr').forEach(row => {
        const itemTotal = parseFloat(row.querySelector('.item-total').textContent.replace('$', ''));
        total += itemTotal;
    });
    document.getElementById('order-total').textContent = `$${total.toFixed(2)}`;
}

function submitOrder() {
    const customerId = document.getElementById('customer_id').value;
    const orderItems = [];
    
    document.querySelectorAll('#order-items tr').forEach(row => {
        const productId = row.dataset.productId;
        const quantity = parseInt(row.querySelector('.item-quantity').value);
        const price = parseFloat(row.querySelector('.item-price').textContent.replace('$', ''));
        
        orderItems.push({
            product_id: parseInt(productId),
            quantity: quantity,
            price: price
        });
    });
    
    if (!customerId || orderItems.length === 0) {
        showToast('Please select a customer and add items to the order', 'error');
        return;
    }
    
    document.getElementById('order_items').value = JSON.stringify(orderItems);
    document.getElementById('order-form').submit();
}