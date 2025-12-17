"""
随机数可视化生成器
生成真实随机数、伪随机数以及7种常见缺陷的随机数图像
Broken! Use MainHD!
已损坏!使用MainHD版本!
"""

import numpy as np
import matplotlib.pyplot as plt
from PIL import Image
import secrets
import hashlib
import os
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
import struct
from typing import List, Tuple

# 创建输出目录
os.makedirs("images", exist_ok=True)


def save_image(data: np.ndarray, filename: str, title: str, cmap='gray'):
    """保存图像到文件"""
    plt.figure(figsize=(10, 10))
    plt.imshow(data, cmap=cmap, interpolation='nearest')
    plt.title(title, fontsize=16, fontweight='bold')
    plt.axis('off')
    plt.colorbar(fraction=0.046, pad=0.04)
    plt.tight_layout()
    plt.savefig(f"images/{filename}", dpi=150, bbox_inches='tight')
    plt.close()
    print(f"已保存: {filename}")


def generate_true_random(width: int = 512, height: int = 512) -> np.ndarray:
    """生成真正的随机数 (使用操作系统提供的随机源)"""
    print("生成真随机数...")
    total_bits = width * height * 8  # 每个像素8位
    random_bytes = secrets.token_bytes(total_bits // 8)

    # 转换为0-255的整数数组
    data = np.frombuffer(random_bytes, dtype=np.uint8)[:width * height]
    return data.reshape((height, width))


def generate_pseudo_random(width: int = 512, height: int = 512, seed: int = 42) -> np.ndarray:
    """生成伪随机数 (使用确定性算法)"""
    print("生成伪随机数...")
    np.random.seed(seed)
    data = np.random.randint(0, 256, size=(height, width), dtype=np.uint8)
    return data


def defect_1_periodic_stripes(width: int = 512, height: int = 512) -> np.ndarray:
    """缺陷1: 周期性条纹 (RNG周期性问题)"""
    print("生成缺陷1: 周期性条纹...")
    data = np.zeros((height, width), dtype=np.uint8)

    # 创建垂直条纹
    for x in range(width):
        if x % 16 < 8:  # 每16像素重复一次
            data[:, x] = np.random.randint(200, 256, height)
        else:
            data[:, x] = np.random.randint(0, 56, height)

    # 添加一些噪声
    noise = np.random.randint(-20, 21, (height, width))
    data = np.clip(data + noise, 0, 255).astype(np.uint8)

    return data


def defect_2_block_patterns(width: int = 512, height: int = 512) -> np.ndarray:
    """缺陷2: 块状图案 (高位比特未充分随机化)"""
    print("生成缺陷2: 块状图案...")
    block_size = 32
    data = np.zeros((height, width), dtype=np.uint8)

    for i in range(0, height, block_size):
        for j in range(0, width, block_size):
            # 每个块使用相同的基值
            base = np.random.randint(0, 256)
            block = base + np.random.randint(-10, 11, (min(block_size, height - i), min(block_size, width - j)))
            data[i:i + block_size, j:j + block_size] = np.clip(block, 0, 255)

    return data.astype(np.uint8)


def defect_3_correlated_bits(width: int = 512, height: int = 512) -> np.ndarray:
    """缺陷3: 比特相关 (相邻像素高度相关)"""
    print("生成缺陷3: 比特相关...")
    data = np.zeros((height, width), dtype=np.uint8)

    # 生成基础噪声
    data[0, 0] = np.random.randint(0, 256)

    for i in range(height):
        for j in range(width):
            if i == 0 and j == 0:
                continue
            elif j == 0:
                # 与上方像素高度相关
                data[i, j] = (data[i - 1, j] + np.random.randint(-20, 21)) % 256
            else:
                # 与左侧像素高度相关
                data[i, j] = (data[i, j - 1] + np.random.randint(-20, 21)) % 256

    return data


def defect_4_biased_distribution(width: int = 512, height: int = 512) -> np.ndarray:
    """缺陷4: 有偏分布 (某些值出现概率异常)"""
    print("生成缺陷4: 有偏分布...")
    data = np.zeros((height, width), dtype=np.uint8)

    # 创建有偏的分布：偏爱100-150之间的值
    for i in range(height):
        for j in range(width):
            r = np.random.random()
            if r < 0.7:  # 70%的概率在100-150之间
                data[i, j] = np.random.randint(100, 151)
            else:
                data[i, j] = np.random.randint(0, 256)

    return data


def defect_5_low_entropy(width: int = 512, height: int = 512) -> np.ndarray:
    """缺陷5: 低熵 (只有少数几个值反复出现)"""
    print("生成缺陷5: 低熵...")
    data = np.zeros((height, width), dtype=np.uint8)

    # 只使用8种不同的灰度值
    limited_values = [0, 32, 64, 96, 128, 160, 192, 224]

    for i in range(height):
        for j in range(width):
            data[i, j] = np.random.choice(limited_values)

    return data


def defect_6_repeating_patterns(width: int = 512, height: int = 512) -> np.ndarray:
    """缺陷6: 重复模式 (小模式不断重复)"""
    print("生成缺陷6: 重复模式...")
    data = np.zeros((height, width), dtype=np.uint8)

    # 创建一个8x8的小模式
    pattern = np.array([
        [255, 0, 255, 0, 255, 0, 255, 0],
        [0, 255, 0, 255, 0, 255, 0, 255],
        [255, 0, 255, 0, 255, 0, 255, 0],
        [0, 255, 0, 255, 0, 255, 0, 255],
        [255, 0, 255, 0, 255, 0, 255, 0],
        [0, 255, 0, 255, 0, 255, 0, 255],
        [255, 0, 255, 0, 255, 0, 255, 0],
        [0, 255, 0, 255, 0, 255, 0, 255]
    ], dtype=np.uint8)

    # 在整个图像中重复这个模式
    pattern_height, pattern_width = pattern.shape
    for i in range(0, height, pattern_height):
        for j in range(0, width, pattern_width):
            h_end = min(i + pattern_height, height)
            w_end = min(j + pattern_width, width)
            h_slice = slice(0, h_end - i)
            w_slice = slice(0, w_end - j)
            data[i:h_end, j:w_end] = pattern[h_slice, w_slice]

    # 添加少量噪声
    noise = np.random.randint(-10, 11, (height, width))
    data = np.clip(data + noise, 0, 255).astype(np.uint8)

    return data


def defect_7_structured_noise(width: int = 512, height: int = 512) -> np.ndarray:
    """缺陷7: 结构化噪声 (可见的几何图案)"""
    print("生成缺陷7: 结构化噪声...")
    data = np.zeros((height, width), dtype=np.float32)

    # 创建正弦波图案
    x = np.linspace(0, 4 * np.pi, width)
    y = np.linspace(0, 4 * np.pi, height)
    X, Y = np.meshgrid(x, y)

    # 叠加多个正弦波
    pattern = (np.sin(X) + np.cos(Y) + np.sin(X + Y) * 0.5 + np.cos(X * 2) * 0.3) / 3

    # 归一化到0-255并添加一些噪声
    pattern = (pattern + 1) * 127.5  # 归一化到0-255范围
    noise = np.random.randn(height, width) * 30  # 高斯噪声

    data = np.clip(pattern + noise, 0, 255).astype(np.uint8)
    return data


def defect_8_debian_bug(width: int = 512, height: int = 512) -> np.ndarray:
    """缺陷8: Debian OpenSSL漏洞模拟 (种子空间极小)"""
    print("生成缺陷8: Debian OpenSSL漏洞模拟...")
    data = np.zeros((height, width), dtype=np.uint8)

    # 模拟只有有限种子的情况
    limited_seeds = list(range(100))  # 只有100个可能的种子

    for i in range(height):
        seed = limited_seeds[i % len(limited_seeds)]
        np.random.seed(seed)
        row = np.random.randint(0, 256, width)
        data[i, :] = row

    return data


def generate_histogram(data: np.ndarray, filename: str, title: str):
    """生成并保存直方图"""
    plt.figure(figsize=(12, 6))

    # 显示图像
    plt.subplot(1, 2, 1)
    plt.imshow(data, cmap='gray', interpolation='nearest')
    plt.title(f"{title}\n图像", fontsize=14)
    plt.axis('off')

    # 显示直方图
    plt.subplot(1, 2, 2)
    plt.hist(data.flatten(), bins=256, range=(0, 255), density=True,
             color='blue', alpha=0.7, edgecolor='black')
    plt.title("灰度值分布直方图", fontsize=14)
    plt.xlabel("灰度值 (0-255)")
    plt.ylabel("频率")
    plt.grid(True, alpha=0.3)

    # 计算并显示统计信息
    mean_val = data.mean()
    std_val = data.std()
    plt.text(0.05, 0.95, f"均值: {mean_val:.2f}\n标准差: {std_val:.2f}",
             transform=plt.gca().transAxes, fontsize=12,
             verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))

    plt.tight_layout()
    plt.savefig(f"images/{filename}", dpi=120, bbox_inches='tight')
    plt.close()
    print(f"已保存直方图: {filename}")


def main():
    """主函数：生成所有类型的随机数图像"""
    width, height = 512, 512

    print("开始生成随机数可视化图像...")
    print("=" * 60)

    # 1. 真随机数
    true_random = generate_true_random(width, height)
    save_image(true_random, "01_true_random.png", "真随机数 (secrets模块)")
    generate_histogram(true_random, "01_true_random_hist.png", "真随机数")

    # 2. 伪随机数
    pseudo_random = generate_pseudo_random(width, height, seed=42)
    save_image(pseudo_random, "02_pseudo_random.png", "伪随机数 (numpy, seed=42)")
    generate_histogram(pseudo_random, "02_pseudo_random_hist.png", "伪随机数")

    # 3-9. 各种缺陷
    defects = [
        (defect_1_periodic_stripes(width, height), "03_defect_periodic_stripes.png", "缺陷1: 周期性条纹"),
        (defect_2_block_patterns(width, height), "04_defect_block_patterns.png", "缺陷2: 块状图案"),
        (defect_3_correlated_bits(width, height), "05_defect_correlated_bits.png", "缺陷3: 比特相关"),
        (defect_4_biased_distribution(width, height), "06_defect_biased_distribution.png", "缺陷4: 有偏分布"),
        (defect_5_low_entropy(width, height), "07_defect_low_entropy.png", "缺陷5: 低熵"),
        (defect_6_repeating_patterns(width, height), "08_defect_repeating_patterns.png", "缺陷6: 重复模式"),
        (defect_7_structured_noise(width, height), "09_defect_structured_noise.png", "缺陷7: 结构化噪声"),
        (defect_8_debian_bug(width, height), "10_defect_debian_bug.png", "缺陷8: Debian OpenSSL漏洞模拟")
    ]

    for i, (data, filename, title) in enumerate(defects, 3):
        save_image(data, filename, title)
        hist_filename = filename.replace('.png', '_hist.png')
        generate_histogram(data, hist_filename, title)

    print("=" * 60)
    print("所有图像已生成完成！")
    print(f"图像保存在: {os.path.abspath('images')}")

    # 生成比较图
    generate_comparison_grid()


def generate_comparison_grid():
    """生成对比网格图"""
    print("生成对比网格图...")

    # 读取部分关键图像
    images_to_compare = [
        ("01_true_random.png", "真随机数"),
        ("02_pseudo_random.png", "伪随机数"),
        ("03_defect_periodic_stripes.png", "周期性条纹"),
        ("04_defect_block_patterns.png", "块状图案"),
        ("06_defect_biased_distribution.png", "有偏分布"),
        ("08_defect_repeating_patterns.png", "重复模式"),
        ("10_defect_debian_bug.png", "Debian漏洞模拟")
    ]

    fig, axes = plt.subplots(2, 4, figsize=(20, 10))
    axes = axes.flatten()

    for idx, (img_file, title) in enumerate(images_to_compare):
        if idx >= len(axes):
            break

        try:
            img = plt.imread(f"images/{img_file}")
            axes[idx].imshow(img, cmap='gray', interpolation='nearest')
            axes[idx].set_title(title, fontsize=12, fontweight='bold')
            axes[idx].axis('off')
        except FileNotFoundError:
            axes[idx].text(0.5, 0.5, f"未找到\n{img_file}",
                           ha='center', va='center', fontsize=10)
            axes[idx].axis('off')

    # 隐藏多余的子图
    for idx in range(len(images_to_compare), len(axes)):
        axes[idx].axis('off')

    plt.suptitle("随机数质量对比", fontsize=16, fontweight='bold', y=1.02)
    plt.tight_layout()
    plt.savefig("images/11_comparison_grid.png", dpi=150, bbox_inches='tight')
    plt.close()

    print("已保存对比网格图: 11_comparison_grid.png")


def analyze_entropy(data: np.ndarray) -> float:
    """计算图像的熵（信息熵）"""
    hist, _ = np.histogram(data.flatten(), bins=256, range=(0, 255), density=True)
    hist = hist[hist > 0]  # 移除零值
    entropy = -np.sum(hist * np.log2(hist))
    return entropy


def generate_statistics_report():
    """生成统计分析报告"""
    print("\n" + "=" * 60)
    print("随机数质量统计分析报告")
    print("=" * 60)

    files = [
        ("真随机数", "01_true_random.png"),
        ("伪随机数", "02_pseudo_random.png"),
        ("周期性条纹", "03_defect_periodic_stripes.png"),
        ("块状图案", "04_defect_block_patterns.png"),
        ("有偏分布", "06_defect_biased_distribution.png")
    ]

    print(f"{'类型':<20} {'均值':<10} {'标准差':<12} {'熵':<10}")
    print("-" * 60)

    for name, file in files:
        try:
            img = plt.imread(f"images/{file}")
            if img.ndim == 3:  # 如果是RGB，转换为灰度
                img = np.mean(img[:, :, :3], axis=2)

            img = (img * 255).astype(np.uint8) if img.max() <= 1 else img

            mean_val = img.mean()
            std_val = img.std()
            entropy_val = analyze_entropy(img)

            print(f"{name:<20} {mean_val:<10.2f} {std_val:<12.2f} {entropy_val:<10.2f}")
        except Exception as e:
            print(f"{name:<20} 错误: {str(e)}")


if __name__ == "__main__":
    main()
    generate_statistics_report()