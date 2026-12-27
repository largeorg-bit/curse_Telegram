from rest_framework.pagination import LimitOffsetPagination


class HabitPagination(LimitOffsetPagination):
    max_limit = 5

    def get_paginated_response(self, data):
        response = super().get_paginated_response(data)
        response.data.update(limit=self.limit, offset=self.offset)
        return response

    def get_paginated_response_schema(self, schema):
        result = super().get_paginated_response_schema(schema)
        for key in ("limit", "offset"):
            result["properties"][key] = {"type": "integer"}
            result["required"].append(key)
        return result
