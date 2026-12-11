from rest_framework.fields import empty
from rest_framework.metadata import SimpleMetadata


class ClinicMetadata(SimpleMetadata):
    def get_field_info(self, field):
        info = super().get_field_info(field)
        info["allow_null"] = field.allow_null
        if hasattr(field, "allow_blank"):
            info["allow_blank"] = field.allow_blank
        if hasattr(field, "child_relation"):
            info["many"] = True
        for attribute in ("max_digits", "decimal_places"):
            value = getattr(field, attribute, None)
            if value is not None:
                info[attribute] = value
        if field.default is not empty and not callable(field.default):
            info["default"] = field.default
        return info
