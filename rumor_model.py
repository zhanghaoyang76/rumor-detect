import os

os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
os.environ["TRANSFORMERS_CACHE"] = "./bert_cache"

import re
import numpy as np
import tensorflow as tf
from tensorflow.keras.layers import Layer
from transformers import BertTokenizer, TFBertModel

SEED = 42
np.random.seed(SEED)
tf.random.set_seed(SEED)

CLASS_MAP = {
    0: "非谣言",
    1: "虚构型谣言",
    2: "夸大型谣言",
    3: "误导型谣言",
    4: "伪科学型谣言"
}
NUM_CLASSES = len(CLASS_MAP)
MAX_LEN = 128
BERT_MODEL_NAME = "bert-base-chinese"


class AttentionLayer(Layer):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def build(self, input_shape):
        self.H = self.add_weight(
            shape=(input_shape[-1], input_shape[-1]),
            initializer="glorot_uniform",
            trainable=True,
            name="attention_weight"
        )
        super().build(input_shape)

    def call(self, x):
        h_star = tf.nn.tanh(tf.matmul(x, self.H))
        e = tf.reduce_sum(h_star, axis=-1, keepdims=True)
        a = tf.nn.softmax(e, axis=1)
        output = x * a
        return tf.reduce_sum(output, axis=1)


def clean_text_simple(text):
    text = re.sub(r"\s+", " ", text)
    return text.strip()


_model = None
_tokenizer = None


def load_model(model_path="best_model.h5", tokenizer_path="./saved_tokenizer"):
    global _model, _tokenizer
    if _model is not None and _tokenizer is not None:
        return _model, _tokenizer

    print("正在加载模型和分词器，请稍候...")
    try:
        _tokenizer = BertTokenizer.from_pretrained(tokenizer_path)
        print("本地分词器加载成功")
    except Exception:
        _tokenizer = BertTokenizer.from_pretrained(BERT_MODEL_NAME, cache_dir="./bert_cache")
        print("从HF下载分词器成功")

    with tf.keras.utils.custom_object_scope({'TFBertModel': TFBertModel}):
        _model = tf.keras.models.load_model(
            model_path,
            custom_objects={"AttentionLayer": AttentionLayer}
        )
    print("模型加载成功")
    return _model, _tokenizer


def predict_rumor(text):
    model, tokenizer = load_model()
    text = clean_text_simple(text)

    encodings = tokenizer(
        text,
        max_length=MAX_LEN,
        truncation=True,
        padding="max_length",
        return_tensors="tf"
    )

    predictions = model.predict(
        [encodings["input_ids"], encodings["attention_mask"]],
        verbose=0
    )

    pred_class = np.argmax(predictions[0])
    confidence = float(np.max(predictions[0]))
    label = CLASS_MAP[pred_class]

    all_confidences = {}
    for i, prob in enumerate(predictions[0]):
        all_confidences[CLASS_MAP[i]] = float(prob)

    return label, confidence, all_confidences
