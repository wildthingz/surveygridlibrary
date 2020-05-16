import unittest


class test_utm_system(unittest.TestCase):
    def test_utm_import(self):
        from surveygrid.utm.utm_system import utm_system

    def test_utm_converter_import(self):
        from surveygrid.utm.utm_system import utm_system_converter


if __name__ == "__main__":
    unittest.main()