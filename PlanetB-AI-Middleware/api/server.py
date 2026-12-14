
from fastapi import FastAPI, HTTPException, Response

from pydantic import BaseModel, Field
from typing import Optional
from io import BytesIO
from contextlib import asynccontextmanager
from threading import Lock

from game.action_executor import ActionExecutor
from game.map_scanner import MapScanner


executor = None

scanner = None

game_lock = Lock()


@asynccontextmanager
async def lifespan(app: FastAPI):

    global executor
    global scanner

    scanner = MapScanner()

    executor = ActionExecutor(
        map_scanner=scanner
    )

    print("Plan B AI Middleware started!")

    print("Shared MapScanner initialized!")

    yield

    print("Plan B AI Middleware stopped!")


app = FastAPI(

    title="Plan B AI Middleware",

    description="External AI interface for Plan B Terraform",

    version="0.2.0",

    lifespan=lifespan

)


class GameAction(BaseModel):

    action: str

    x: Optional[int] = None

    y: Optional[int] = None

    key: Optional[str] = None

    button: Optional[str] = "left"


class MapScanRequest(BaseModel):

    start_x: int = Field(default=919, ge=0)

    start_y: int = Field(default=469, ge=0)

    end_x: int = Field(default=1019, ge=0)

    end_y: int = Field(default=569, ge=0)

    step: int = Field(default=25, ge=1)

    check_interval: int = Field(default=10, ge=1)


@app.get("/")
def root():

    return {

        "status": "online",

        "game": "Plan B Terraform",

        "version": "0.2.0"

    }


@app.get("/health")
def health():

    return {

        "status": "healthy",

        "middleware": "running",

        "scanner_initialized": scanner is not None,

        "executor_initialized": executor is not None

    }


@app.post("/action")
def perform_action(action: GameAction):

    with game_lock:

        try:

            result = executor.execute(
                action.model_dump(exclude_none=True)
            )

            return result

        except (ValueError, KeyError) as error:

            raise HTTPException(
                status_code=400,
                detail=str(error)
            )

        except RuntimeError as error:

            raise HTTPException(
                status_code=409,
                detail=str(error)
            )


@app.get("/screenshot")
def get_screenshot():

    with game_lock:

        try:

            image = executor.controller.capture_screen()

            buffer = BytesIO()

            image.save(buffer, format="PNG")

            return Response(

                content=buffer.getvalue(),

                media_type="image/png"

            )

        except Exception as error:

            raise HTTPException(

                status_code=500,

                detail=str(error)

            )


@app.post("/map/scan")
def scan_map(request: MapScanRequest):

    with game_lock:

        if (
            request.start_x > request.end_x
            or request.start_y > request.end_y
        ):

            raise HTTPException(

                status_code=400,

                detail="Invalid scan region"

            )

        width = scanner.tile_info.controller.game.width

        height = scanner.tile_info.controller.game.height

        if (
            request.end_x >= width
            or request.end_y >= height
        ):

            raise HTTPException(

                status_code=400,

                detail="Scan region outside game window"

            )

        total_points = (

            len(range(
                request.start_x,
                request.end_x + 1,
                request.step
            ))

            *

            len(range(
                request.start_y,
                request.end_y + 1,
                request.step
            ))

        )

        if total_points > 1000:

            raise HTTPException(

                status_code=400,

                detail="Maximum 1000 scan points allowed"

            )

        tiles = scanner.scan_region(

            start_x=request.start_x,

            start_y=request.start_y,

            end_x=request.end_x,

            end_y=request.end_y,

            step=request.step,

            check_interval=request.check_interval

        )

        status = scanner.get_status()

        if not tiles or status["status"] != "VALID":

            raise HTTPException(

                status_code=409,

                detail={

                    "message": "Map scan failed",

                    "screen_model": status

                }

            )

        return {

            "success": True,

            "tile_count": len(tiles),

            "screen_model": status

        }


@app.get("/map/status")
def get_map_status():

    with game_lock:

        return scanner.get_status()


@app.get("/map/tiles")
def get_map_tiles():

    with game_lock:

        try:

            tiles = scanner.get_tiles()

            return {

                "success": True,

                "tile_count": len(tiles),

                "screen_model": scanner.get_status(),

                "tiles": tiles

            }

        except RuntimeError as error:

            raise HTTPException(

                status_code=409,

                detail={

                    "message": str(error),

                    "screen_model": scanner.get_status()

                }

            )
