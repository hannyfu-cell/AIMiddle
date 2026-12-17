from abc import ABC, abstractmethod


class BaseProvider(ABC):
    def __init__(self, model):
        if not isinstance(model, str) or not model.strip():
            raise ValueError("Model name must not be empty!")
        self.model = model.strip()

    @abstractmethod
    def get_provider_name(self):
        pass

    def get_model_name(self):
        return self.model

    def get_info(self):
        return {"provider": self.get_provider_name(), "model": self.get_model_name()}

    @abstractmethod
    def analyze_image(self, image, prompt):
        pass

    @abstractmethod
    def decide_action(self, image, objective, tools, history=None, memory=None):
        pass
