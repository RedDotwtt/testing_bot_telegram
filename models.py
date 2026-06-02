import yaml
import random

class Item:
    def __init__(self, item_id, question, options, answer):
        self.id = item_id
        self.question = question
        self.options = options
        self.answer = answer

class ItemCollection:
    def __init__(self, yaml_filepath):
        self.test_name = ""
        self.time_limit = 0
        self.items = []
        self._load_yaml(yaml_filepath)

    def _load_yaml(self, filepath):
        with open(filepath, 'r', encoding='utf-8') as file:
            data = yaml.safe_load(file)
            self.test_name = data['test_name']
            self.time_limit = data['time_limit']
            for q in data['questions']:
                self.items.append(Item(q['id'], q['question'], q['options'], q['answer']))

    def shuffle(self):
        random.shuffle(self.items)

class Engine:
    def __init__(self, item_collection):
        self.collection = item_collection
        self.current_index = 0
        self.user_answers = {}

    def get_next_question(self):
        if self.current_index < len(self.collection.items):
            item = self.collection.items[self.current_index]
            self.current_index += 1
            return item
        return None

    def record_answer(self, item_id, answer_index):
        self.user_answers[item_id] = answer_index

class Statistics:
    @staticmethod
    def calculate_score(engine):
        correct = 0
        total = len(engine.collection.items)
        for item in engine.collection.items:
            if engine.user_answers.get(item.id) == item.answer:
                correct += 1
        return (correct / total) * 100 if total > 0 else 0