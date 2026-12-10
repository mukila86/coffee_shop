
console.log("Feel Good Coffee Website Loaded!");

function increaseQuantity() {
    let quantity = document.getElementById("quantity");

    if (quantity) {
        quantity.value = Number(quantity.value) + 1;
    }
}

function decreaseQuantity() {
    let quantity = document.getElementById("quantity");

    if (quantity && Number(quantity.value) > 1) {
        quantity.value = Number(quantity.value) - 1;
    }
}
