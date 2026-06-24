# ==================== 气象谣言识别 - 交互式推理程序 ====================
# 功能：加载训练好的 .h5 模型，手动输入文本，实时预测谣言类型
# =====================================================================
import os

os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"
import numpy as np
import re
import tensorflow as tf
from tensorflow.keras.layers import Layer
from transformers import BertTokenizer

# ==================== 全局配置 ====================
MAX_LEN = 128
CLASS_MAP = {
    0: "非谣言",
    1: "虚构型谣言",
    2: "夸大型谣言",
    3: "误导型谣言",
    4: "伪科学型谣言"
}


# ==================== 必须加载自定义Attention层 ====================
class AttentionLayer(Layer):
    """与训练时完全一致的注意力层（必须定义，否则无法加载模型）"""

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


# ==================== 文本清洗 ====================
def clean_text_simple(text):
    text = re.sub(r"\s+", " ", text)
    return text.strip()


# ==================== 修正后的模型加载函数 ====================
def load_trained_model():
    print("正在加载模型...")
    from transformers import TFBertModel  # 必须导入

    # 注册TFBertModel和自定义Attention层
    with tf.keras.utils.custom_object_scope({'TFBertModel': TFBertModel}):
        tokenizer = BertTokenizer.from_pretrained("./saved_tokenizer")
        model = tf.keras.models.load_model(
            "best_model.h5",
            custom_objects={"AttentionLayer": AttentionLayer}
        )
    print("模型加载完成！\n")
    return model, tokenizer


# ==================== 预测函数 ====================
def predict_single_text(text, model, tokenizer):
    text = clean_text_simple(text)
    encoding = tokenizer(
        text,
        max_length=MAX_LEN,
        truncation=True,
        padding="max_length",
        return_tensors="tf"
    )
    pred_probs = model.predict(
        [encoding["input_ids"], encoding["attention_mask"]],
        verbose=0
    )
    pred_class = np.argmax(pred_probs[0])
    confidence = float(np.max(pred_probs[0]))
    result = CLASS_MAP[pred_class]
    return result, confidence


# ==================== 交互式主程序 ====================
def interactive_inference():
    model, tokenizer = load_trained_model()

    print("=" * 60)
    print("        气象谣言识别系统（交互式）")
    print("  输入文本 → 自动判断：非谣言/虚构/夸大/误导/伪科学")
    print("  输入 exit 或 quit 退出程序")
    print("=" * 60)

    while True:
        user_input = input("\n请输入需要检测的文本：")
        if user_input.lower() in ["exit", "quit", "退出"]:
            print("\n程序已退出！")
            break
        if len(user_input.strip()) < 2:
            print("输入文本过短，请重新输入！")
            continue

        # 预测
        result, confidence = predict_single_text(user_input, model, tokenizer)

        # 输出结果
        print(f"\n→ 预测结果：{result}")
        print(f"→ 置信度：{confidence:.4f}")

        # 高置信度提示
        if confidence >= 0.8:
            print("→ 模型判定：可信度高 ✅")
        elif confidence >= 0.5:
            print("→ 模型判定：可信度中等 ⚠️")
        else:
            print("→ 模型判定：可信度较低 ❓")


# ==================== 运行 ====================
if __name__ == "__main__":
    interactive_inference()