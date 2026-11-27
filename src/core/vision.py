import mss

import time
from pathlib import Path
from dataclasses import dataclass

import cv2
import numpy as np
import pyautogui
from loguru import logger


@dataclass
class MatchResult:
    x: int
    y: int
    width: int
    height: int
    confidence: float

    @property
    def center(self) -> tuple[int, int]:
        return (
            self.x + self.width // 2,
            self.y + self.height // 2,
        )


class VisionEngine:

    def __init__(
        self,
        templates_dir="assets/templates",
        confidence=0.90,
    ):
        self.templates_dir = Path(templates_dir)
        self.confidence = confidence

    def capture(self, region=None):

        with mss.MSS() as sct:

            if region is None:

                # Preserva o comportamento anterior:
                # captura padrão do monitor principal.
                monitor = next(
                    item
                    for item in sct.monitors[1:]
                    if item.get("is_primary")
                )

                capture_region = {
                    "left": monitor["left"],
                    "top": monitor["top"],
                    "width": monitor["width"],
                    "height": monitor["height"],
                }

            else:

                left, top, width, height = region

                if width <= 0 or height <= 0:
                    raise ValueError(
                        "Região de captura inválida"
                    )

                capture_region = {
                    "left": left,
                    "top": top,
                    "width": width,
                    "height": height,
                }

            virtual = sct.monitors[0]

            if not (
                capture_region["left"] >= virtual["left"]
                and capture_region["top"] >= virtual["top"]
                and capture_region["left"]
                + capture_region["width"]
                <= virtual["left"] + virtual["width"]
                and capture_region["top"]
                + capture_region["height"]
                <= virtual["top"] + virtual["height"]
            ):
                raise RuntimeError(
                    "Região fora da área de trabalho virtual"
                )

            screenshot = np.array(
                sct.grab(capture_region)
            )

            return cv2.cvtColor(
                screenshot,
                cv2.COLOR_BGRA2BGR,
            )

    def save_screenshot(
        self,
        filename,
        region=None,
    ):
        path = Path("storage/screenshots") / filename
        path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        image = self.capture(region)

        if not cv2.imwrite(str(path), image):
            raise RuntimeError(
                f"Falha ao salvar captura: {path}"
            )

        logger.info(f"Captura salva: {path}")

        return path

    def find(
        self,
        template_name,
        region=None,
        confidence=None,
    ):
        path = self.templates_dir / template_name

        template = cv2.imread(str(path))

        if template is None:
            raise FileNotFoundError(
                f"Template inválido: {path}"
            )

        screenshot = self.capture(region)

        height, width = template.shape[:2]
        screen_height, screen_width = screenshot.shape[:2]

        if width > screen_width or height > screen_height:
            raise ValueError(
                "Template maior que a área pesquisada"
            )

        threshold = (
            self.confidence
            if confidence is None
            else confidence
        )

        result = cv2.matchTemplate(
            screenshot,
            template,
            cv2.TM_CCOEFF_NORMED,
        )

        _, max_value, _, max_location = cv2.minMaxLoc(
            result
        )

        logger.debug(
            f"Template: {template_name} | "
            f"Confiança: {max_value:.2%}"
        )

        if max_value < threshold:
            return None

        offset_x = region[0] if region else 0
        offset_y = region[1] if region else 0

        return MatchResult(
            x=max_location[0] + offset_x,
            y=max_location[1] + offset_y,
            width=width,
            height=height,
            confidence=max_value,
        )


    def wait_for_any(
        self,
        templates,
        timeout=30,
        region=None,
        confidence=None,
    ):
        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            matches = []

            for template in templates:

                match = self.find(
                    template,
                    region=region,
                    confidence=confidence,
                )

                if match is not None:
                    matches.append(
                        (template, match)
                    )

            if matches:

                template, best_match = max(
                    matches,
                    key=lambda item: item[1].confidence,
                )

                logger.success(
                    f"Template localizado: {template} | "
                    f"Confiança: "
                    f"{best_match.confidence:.2%}"
                )

                return best_match

            time.sleep(0.5)

        raise TimeoutError(
            f"Nenhum template localizado: {templates}"
        )


    def wait_for(
        self,
        template_name,
        timeout=30,
        region=None,
        confidence=None,
    ):
        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            match = self.find(
                template_name,
                region=region,
                confidence=confidence,
            )

            if match:
                logger.success(
                    f"Elemento localizado: {template_name}"
                )
                return match

            time.sleep(0.5)

        raise TimeoutError(
            f"Elemento não encontrado: {template_name}"
        )
