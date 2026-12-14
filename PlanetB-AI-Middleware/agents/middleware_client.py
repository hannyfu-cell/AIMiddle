import requests

from io import BytesIO
from pathlib import Path
from PIL import Image

class MiddlewareClient:

    def __init__(
        self,
        base_url="http://127.0.0.1:8000",
        timeout=120
    ):

        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

        self.session = requests.Session()

    # ==========================================
    # HTTP COMMUNICATION
    # ==========================================

    def request(
        self,
        method,
        endpoint,
        **kwargs
    ):

        url = f"{self.base_url}{endpoint}"

        try:

            response = self.session.request(
                method=method,
                url=url,
                timeout=self.timeout,
                **kwargs
            )

        except requests.exceptions.Timeout as error:

            raise RuntimeError(
                "Middleware request timed out!"
            ) from error

        except requests.exceptions.ConnectionError as error:

            raise RuntimeError(
                "Could not connect to middleware!"
            ) from error

        if not response.ok:

            try:

                detail = response.json().get(
                    "detail",
                    response.text
                )

            except ValueError:

                detail = response.text

            raise RuntimeError(
                f"Middleware error "
                f"{response.status_code}: {detail}"
            )

        return response

    # ==========================================
    # CONNECTION
    # ==========================================

    def get_info(self):

        return self.request(
            "GET",
            "/"
        ).json()

    def health(self):

        return self.request(
            "GET",
            "/health"
        ).json()

    # ==========================================
    # OBSERVATION
    # ==========================================

    def get_screenshot(self):

        response = self.request(
            "GET",
            "/screenshot"
        )

        with Image.open(
            BytesIO(response.content)
        ) as image:

            return image.convert("RGB")

    def save_screenshot(
        self,
        filename="agent_screenshot.png"
    ):

        image = self.get_screenshot()

        path = Path(filename)

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        image.save(path)

        return str(path)

    # ==========================================
    # GAME ACTIONS
    # ==========================================

    def execute_action(
        self,
        action,
        **parameters
    ):

        payload = {
            "action": action,
            **parameters
        }

        return self.request(
            "POST",
            "/action",
            json=payload
        ).json()

    def move_mouse(self, x, y):

        return self.execute_action(
            "move_mouse",
            x=x,
            y=y
        )

    def click(
        self,
        x,
        y,
        button="left"
    ):

        return self.execute_action(
            "click",
            x=x,
            y=y,
            button=button
        )

    def press_key(self, key):

        return self.execute_action(
            "press_key",
            key=key
        )

    # ==========================================
    # MAP ACCESS
    # ==========================================

    def get_map_status(self):

        return self.request(
            "GET",
            "/map/status"
        ).json()

    def get_map_tiles(self):

        return self.request(
            "GET",
            "/map/tiles"
        ).json()

    def scan_region(
        self,
        start_x,
        start_y,
        end_x,
        end_y,
        step=25,
        check_interval=10
    ):

        payload = {
            "start_x": start_x,
            "start_y": start_y,
            "end_x": end_x,
            "end_y": end_y,
            "step": step,
            "check_interval": check_interval
        }

        return self.request(
            "POST",
            "/map/scan",
            json=payload
        ).json()

    # ==========================================
    # CLEANUP
    # ==========================================

    def close(self):

        self.session.close()

if __name__ == "__main__":

    client = MiddlewareClient()

    try:

        print(
            "\n========== MIDDLEWARE CONNECTION =========="
        )

        print(client.get_info())

        print(
            "\n========== HEALTH CHECK =========="
        )

        print(client.health())

        print(
            "\n========== SCREENSHOT =========="
        )

        image = client.get_screenshot()

        print(f"Image size: {image.size}")
        print(f"Image mode: {image.mode}")

        image.save("agent_screenshot.png")

        print(
            "Screenshot saved: agent_screenshot.png"
        )

        print(
            "\n========== MAP STATUS =========="
        )

        print(client.get_map_status())

        print(
            "\nMiddleware client test successful!"
        )

    except RuntimeError as error:

        print(f"\nERROR: {error}")

        raise SystemExit(1)

    finally:

        client.close()