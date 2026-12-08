"""Client regressions found by testing the wheel against the backend.

Each test talks to an httpx MockTransport, so no backend is needed.
"""

import json
import uuid

import attrs
import httpx

from shop_virge_api_client import AuthenticatedClient
from shop_virge_api_client.api.categories import (
    get_category_products_shops_shop_id_categories_category_id_products_get as category_products,
)
from shop_virge_api_client.api.shops import (
    get_multi_with_attributes_shops_shop_id_products_with_attributes_get as products_with_attributes,
)
from shop_virge_api_client.api.shops import (
    get_product_attributes,
    list_products,
    update_product,
)
from shop_virge_api_client.models import (
    ProductCreate,
    ProductUpdate,
    ProductWithAttributes,
    ProductWithDefaultPrice,
)

SHOP_ID = uuid.uuid4()
PRODUCT_ID = uuid.uuid4()
CATEGORY_ID = uuid.uuid4()

PRODUCT = {
    "id": str(PRODUCT_ID),
    "shop_id": str(SHOP_ID),
    "max_one": False,
    "shippable": True,
    "featured": False,
    "new_product": False,
    "tax_category": "standard",
    "price": 6.2,
    "stock": 0,
    "translation": {
        "main_name": "Mug",
        "main_description": "A mug",
        "main_description_short": "Mug",
    },
    "prices": None,
}
PRODUCT_WITH_ATTRIBUTES = {
    "product": PRODUCT,
    "attributes": [{"attribute_id": str(uuid.uuid4()), "attribute_name": "Color"}],
}


def make_client(payload, requests=None, **kwargs) -> AuthenticatedClient:
    def handler(request: httpx.Request) -> httpx.Response:
        if requests is not None:
            requests.append(request)
        return httpx.Response(200, json=payload)

    return AuthenticatedClient(
        base_url="http://test",
        token="t",
        httpx_args={"transport": httpx.MockTransport(handler)},
        **kwargs,
    )


def test_list_products_parses_200():
    response = list_products.sync_detailed(SHOP_ID, client=make_client([PRODUCT]))
    assert response.status_code == 200
    assert isinstance(response.parsed, list)
    assert isinstance(response.parsed[0], ProductWithDefaultPrice)
    assert response.parsed[0].id == PRODUCT_ID


def test_list_products_with_attributes_parses_200():
    response = products_with_attributes.sync_detailed(
        SHOP_ID, client=make_client([PRODUCT_WITH_ATTRIBUTES])
    )
    assert isinstance(response.parsed, list)
    assert isinstance(response.parsed[0], ProductWithAttributes)
    assert response.parsed[0].product.id == PRODUCT_ID


def test_get_product_with_attributes_parses_200():
    response = get_product_attributes.sync_detailed(
        SHOP_ID, PRODUCT_ID, client=make_client(PRODUCT_WITH_ATTRIBUTES)
    )
    assert isinstance(response.parsed, ProductWithAttributes)
    assert response.parsed.attributes[0].attribute_name == "Color"


def test_category_products_parses_200():
    response = category_products.sync_detailed(
        SHOP_ID, CATEGORY_ID, client=make_client([PRODUCT_WITH_ATTRIBUTES])
    )
    assert isinstance(response.parsed, list)
    assert isinstance(response.parsed[0], ProductWithAttributes)


def test_strict_mode_accepts_successful_product_list():
    # Before the fix this raised errors.UnexpectedStatus(200).
    client = make_client([PRODUCT], raise_on_unexpected_status=True)
    products = list_products.sync(SHOP_ID, client=client)
    assert isinstance(products[0], ProductWithDefaultPrice)


def test_price_only_update_does_not_send_stock():
    requests: list[httpx.Request] = []
    update_product.sync_detailed(
        SHOP_ID,
        PRODUCT_ID,
        client=make_client({}, requests),
        body=ProductUpdate(price=6.2),
    )
    assert requests[0].method == "PUT"
    assert json.loads(requests[0].content) == {"price": 6.2}


def test_create_keeps_stock_default():
    # Only update schemas lose their defaults; creation still defaults stock to 1.
    assert attrs.fields(ProductCreate).stock.default == 1
