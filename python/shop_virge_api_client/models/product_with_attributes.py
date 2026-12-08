from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.product_attribute_item import ProductAttributeItem
    from ..models.product_with_default_price import ProductWithDefaultPrice


T = TypeVar("T", bound="ProductWithAttributes")


@_attrs_define
class ProductWithAttributes:
    """Schema for a product along with its associated attributes.

    Attributes:
        product (ProductWithDefaultPrice):
        attributes (list[ProductAttributeItem] | Unset):
    """

    product: ProductWithDefaultPrice
    attributes: list[ProductAttributeItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product = self.product.to_dict()

        attributes: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.attributes, Unset):
            attributes = []
            for attributes_item_data in self.attributes:
                attributes_item = attributes_item_data.to_dict()
                attributes.append(attributes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product": product,
            }
        )
        if attributes is not UNSET:
            field_dict["attributes"] = attributes

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.product_attribute_item import ProductAttributeItem
        from ..models.product_with_default_price import ProductWithDefaultPrice

        d = dict(src_dict)
        product = ProductWithDefaultPrice.from_dict(d.pop("product"))

        _attributes = d.pop("attributes", UNSET)
        attributes: list[ProductAttributeItem] | Unset = UNSET
        if _attributes is not UNSET:
            attributes = []
            for attributes_item_data in _attributes:
                attributes_item = ProductAttributeItem.from_dict(attributes_item_data)

                attributes.append(attributes_item)

        product_with_attributes = cls(
            product=product,
            attributes=attributes,
        )

        product_with_attributes.additional_properties = d
        return product_with_attributes

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
