import unittest

from main import app


def flatten_routes(routes):
    result = []
    for route in routes:
        if hasattr(route, "routes") and not hasattr(route, "path"):
            router_obj = getattr(route, "original_router", route)
            result.extend(flatten_routes(getattr(router_obj, "routes", [])))
        elif getattr(route, "path", None):
            result.append(route)
    return result


class RouteConflictTest(unittest.TestCase):
    def test_animals_html_and_api_do_not_share_same_get_route(self):
        routes = flatten_routes(app.routes)
        animals_routes = [
            r for r in routes
            if getattr(r, "path", None) == "/animals" and "GET" in getattr(r, "methods", set())
        ]
        animals_page_routes = [
            r for r in routes
            if getattr(r, "path", None) == "/animals-page" and "GET" in getattr(r, "methods", set())
        ]

        self.assertEqual(len(animals_routes), 1)
        self.assertEqual(len(animals_page_routes), 1)

    def test_treatment_requests_list_route_exists(self):
        routes = flatten_routes(app.routes)
        treatment_request_list_routes = [
            r for r in routes
            if getattr(r, "path", None) == "/treatment-requests" and "GET" in getattr(r, "methods", set())
        ]
        treatment_request_detail_routes = [
            r for r in routes
            if getattr(r, "path", None) == "/treatment-requests/{request_id}" and "GET" in getattr(r, "methods", set())
        ]

        self.assertEqual(len(treatment_request_list_routes), 1)
        self.assertEqual(len(treatment_request_detail_routes), 1)

    def test_veterinarian_route_exists(self):
        routes = flatten_routes(app.routes)
        vet_routes = [
            r for r in routes
            if getattr(r, "path", None) == "/auth/veterinarians" and "GET" in getattr(r, "methods", set())
        ]
        self.assertEqual(len(vet_routes), 1)

    def test_treatment_request_model_is_registered(self):
        from app.db.session import Base
        table_names = set(Base.metadata.tables.keys())
        self.assertIn("treatment_requests", table_names)

    def test_user_role_name_is_available_for_nested_response_schema(self):
        from app.models.user import Role, User
        from app.schemas.auth import UserOut

        role = Role(role_id=1, role_name="veterinarian")
        user = User(
            user_id=10,
            name="Dr. Test",
            email="vet@example.com",
            hashed_password="hashed",
            phone_number="9998887776",
            role_id=1,
            role=role,
        )

        user_out = UserOut.model_validate(user)
        self.assertEqual(user_out.role_name, "veterinarian")

    def test_animal_treatments_list_route_exists(self):
        routes = flatten_routes(app.routes)
        animal_treatment_list_routes = [
            r for r in routes
            if getattr(r, "path", None) == "/animals/{animal_id}/treatments" and "GET" in getattr(r, "methods", set())
        ]

        self.assertEqual(len(animal_treatment_list_routes), 1)

    def test_lab_test_page_has_render_target(self):
        template_path = "frontend/templates/lab-test.html"
        with open(template_path, "r", encoding="utf-8") as f:
            html = f.read()

        self.assertIn('id="lab-tests-container"', html)


if __name__ == "__main__":
    unittest.main()
