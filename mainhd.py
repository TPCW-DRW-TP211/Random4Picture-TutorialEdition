"""
随机数可视化生成器 - 高清大图版本
生成真实随机数、伪随机数以及7种常见缺陷的随机数图像（高分辨率版本）
"""

import numpy as np
import matplotlib.pyplot as plt
from PIL import Image
import secrets
import hashlib
import os
import struct
from typing import List, Tuple
import warnings
warnings.filterwarnings('ignore')

# 创建输出目录
os.makedirs("images_hd", exist_ok=True)

# 配置参数 - 增大图像尺寸
IMG_WIDTH = 1024  # 增加为1024像素
IMG_HEIGHT = 1024  # 增加为1024像素
DPI = 300  # 提高DPI以获得打印质量
FIGURE_SIZE = (16, 16)  # 增大图形尺寸
HISTOGRAM_SIZE = (20, 8)  # 增大直方图尺寸

def save_image(data: np.ndarray, filename: str, title: str, cmap='gray', figsize=FIGURE_SIZE):
    """保存高清图像到文件"""
    plt.figure(figsize=figsize, dpi=DPI//2)  # 使用更高DPI

    # 创建子图布局
    plt.imshow(data, cmap=cmap, interpolation='nearest', aspect='auto')
    plt.title(f"{title}\n(分辨率: {data.shape[1]}x{data.shape[0]})",
              fontsize=24, fontweight='bold', pad=20)
    plt.axis('off')

    # 添加颜色条
    cbar = plt.colorbar(fraction=0.046, pad=0.04, shrink=0.8)
    cbar.ax.tick_params(labelsize=12)

    plt.tight_layout()
    plt.savefig(f"images_hd/{filename}", dpi=DPI, bbox_inches='tight',
                facecolor='white', edgecolor='none')
    plt.close()
    print(f"已保存高清图像: {filename} ({data.shape[1]}x{data.shape[0]})")

def generate_true_random(width: int = IMG_WIDTH, height: int = IMG_HEIGHT) -> np.ndarray:
    """生成真正的随机数 (使用操作系统提供的随机源)"""
    print("生成真随机数...")
    total_bits = width * height * 8
    random_bytes = secrets.token_bytes(total_bits // 8)

    # 转换为0-255的整数数组
    data = np.frombuffer(random_bytes, dtype=np.uint8)[:width*height]
    return data.reshape((height, width))

def generate_pseudo_random(width: int = IMG_WIDTH, height: int = IMG_HEIGHT, seed: int = 42) -> np.ndarray:
    """生成伪随机数 (使用确定性算法)"""
    print("生成伪随机数...")
    np.random.seed(seed)
    data = np.random.randint(0, 256, size=(height, width), dtype=np.uint8)
    return data

def defect_1_periodic_stripes(width: int = IMG_WIDTH, height: int = IMG_HEIGHT) -> np.ndarray:
    """缺陷1: 周期性条纹 (RNG周期性问题) - 放大效果"""
    print("生成缺陷1: 周期性条纹...")
    data = np.zeros((height, width), dtype=np.uint8)

    # 创建更明显的垂直条纹
    stripe_width = 32  # 增大条纹宽度
    for x in range(width):
        if (x // stripe_width) % 2 == 0:  # 每32像素交替
            data[:, x] = np.random.randint(200, 256, height)
        else:
            data[:, x] = np.random.randint(0, 100, height)

    # 添加少量噪声以避免完全均匀
    noise = np.random.randint(-30, 31, (height, width))
    data = np.clip(data + noise, 0, 255).astype(np.uint8)

    return data

def defect_2_block_patterns(width: int = IMG_WIDTH, height: int = IMG_HEIGHT) -> np.ndarray:
    """缺陷2: 块状图案 (高位比特未充分随机化) - 增大块尺寸"""
    print("生成缺陷2: 块状图案...")
    block_size = 64  # 增大块尺寸
    data = np.zeros((height, width), dtype=np.uint8)

    for i in range(0, height, block_size):
        for j in range(0, width, block_size):
            # 每个块使用相同的基值，但块内有些变化
            base = np.random.randint(0, 256)
            # 块内添加渐变
            block_height = min(block_size, height - i)
            block_width = min(block_size, width - j)

            # 创建渐变块
            y_grad = np.linspace(0, 1, block_height).reshape(-1, 1)
            x_grad = np.linspace(0, 1, block_width).reshape(1, -1)
            grad = (y_grad + x_grad) / 2

            block = base + grad * 50 - 25  # -25到+25的渐变
            block += np.random.randint(-15, 16, (block_height, block_width))

            data[i:i+block_size, j:j+block_size] = np.clip(block, 0, 255)

    return data.astype(np.uint8)

def defect_3_correlated_bits(width: int = IMG_WIDTH, height: int = IMG_HEIGHT) -> np.ndarray:
    """缺陷3: 比特相关 (相邻像素高度相关) - 更明显的相关效果"""
    print("生成缺陷3: 比特相关...")
    data = np.zeros((height, width), dtype=np.float32)

    # 生成基础值
    data[0, 0] = np.random.randint(0, 256)

    # 增加相关性强度
    correlation_strength = 0.9

    for i in range(height):
        for j in range(width):
            if i == 0 and j == 0:
                continue

            # 加权平均周围的像素
            neighbors = []
            weights = []

            if i > 0:
                neighbors.append(data[i-1, j])
                weights.append(0.4 * correlation_strength)
            if j > 0:
                neighbors.append(data[i, j-1])
                weights.append(0.4 * correlation_strength)
            if i > 0 and j > 0:
                neighbors.append(data[i-1, j-1])
                weights.append(0.2 * correlation_strength)

            if neighbors:
                weighted_avg = np.average(neighbors, weights=weights[:len(neighbors)])
                # 添加少量新随机性
                new_value = weighted_avg + np.random.randn() * 30 * (1 - correlation_strength)
                data[i, j] = np.clip(new_value, 0, 255)
            else:
                data[i, j] = np.random.randint(0, 256)

    return data.astype(np.uint8)

def defect_4_biased_distribution(width: int = IMG_WIDTH, height: int = IMG_HEIGHT) -> np.ndarray:
    """缺陷4: 有偏分布 (某些值出现概率异常) - 更明显的偏差"""
    print("生成缺陷4: 有偏分布...")
    data = np.zeros((height, width), dtype=np.uint8)

    # 创建更明显的有偏分布：偏爱高亮度值
    bias_strength = 0.8  # 偏差强度

    for i in range(height):
        for j in range(width):
            r = np.random.random()
            if r < bias_strength:  # 80%的概率在高亮度区域
                # 高亮度区域 (180-255)
                if r < bias_strength * 0.7:
                    data[i, j] = np.random.randint(200, 231)  # 很亮
                else:
                    data[i, j] = np.random.randint(180, 201)  # 较亮
            else:
                # 剩余20%在整个范围
                data[i, j] = np.random.randint(0, 256)

    return data

def defect_5_low_entropy(width: int = IMG_WIDTH, height: int = IMG_HEIGHT) -> np.ndarray:
    """缺陷5: 低熵 (只有少数几个值反复出现) - 减少颜色数量"""
    print("生成缺陷5: 低熵...")
    data = np.zeros((height, width), dtype=np.uint8)

    # 只使用4种不同的灰度值（更极端）
    limited_values = [0, 85, 170, 255]  # 只有黑、深灰、浅灰、白

    # 创建一些空间变化
    for i in range(height):
        row_pattern = (i // 16) % len(limited_values)
        for j in range(width):
            col_pattern = (j // 16) % len(limited_values)
            # 简单交替模式
            if (i + j) % 2 == 0:
                data[i, j] = limited_values[row_pattern]
            else:
                data[i, j] = limited_values[col_pattern]

    # 添加少量随机选择
    mask = np.random.random((height, width)) < 0.3
    random_indices = np.random.choice(len(limited_values), size=(height, width))
    data[mask] = np.array(limited_values)[random_indices[mask]]

    return data

def defect_6_repeating_patterns(width: int = IMG_WIDTH, height: int = IMG_HEIGHT) -> np.ndarray:
    """缺陷6: 重复模式 (小模式不断重复) - 更复杂的模式"""
    print("生成缺陷6: 重复模式...")
    data = np.zeros((height, width), dtype=np.uint8)

    # 创建一个16x16的更复杂模式
    pattern_size = 32  # 增大模式尺寸
    pattern = np.zeros((pattern_size, pattern_size), dtype=np.uint8)

    # 创建圆形渐变模式
    center = pattern_size // 2
    for i in range(pattern_size):
        for j in range(pattern_size):
            distance = np.sqrt((i - center)**2 + (j - center)**2)
            value = 255 * (1 - distance / (pattern_size / 2))
            pattern[i, j] = np.clip(value, 0, 255)

    # 添加棋盘格叠加
    checker = np.fromfunction(lambda i, j: ((i//8 + j//8) % 2) * 100, (pattern_size, pattern_size))
    pattern = np.clip(pattern.astype(float) + checker, 0, 255).astype(np.uint8)

    # 在整个图像中重复这个模式
    for i in range(0, height, pattern_size):
        for j in range(0, width, pattern_size):
            h_end = min(i + pattern_size, height)
            w_end = min(j + pattern_size, width)
            h_slice = slice(0, h_end - i)
            w_slice = slice(0, w_end - j)
            data[i:h_end, j:w_end] = pattern[h_slice, w_slice]

    # 添加少量噪声
    noise = np.random.randint(-20, 21, (height, width))
    data = np.clip(data + noise, 0, 255).astype(np.uint8)

    return data

def defect_7_structured_noise(width: int = IMG_WIDTH, height: int = IMG_HEIGHT) -> np.ndarray:
    """缺陷7: 结构化噪声 (可见的几何图案) - 更复杂的结构"""
    print("生成缺陷7: 结构化噪声...")
    data = np.zeros((height, width), dtype=np.float32)

    # 创建网格坐标
    x = np.linspace(0, 6*np.pi, width)
    y = np.linspace(0, 6*np.pi, height)
    X, Y = np.meshgrid(x, y)

    # 叠加多个复杂的波形
    pattern = (
        np.sin(X) * 0.7 +
        np.cos(Y*1.5) * 0.5 +
        np.sin(np.sqrt(X**2 + Y**2)) * 0.6 +  # 圆形波
        np.cos(X*Y*0.01) * 0.3 +  # 对角线波
        np.sin(X*3 + Y*2) * 0.4
    ) / 2.5

    # 归一化到0-255
    pattern = (pattern + 1) * 127.5

    # 添加分层噪声
    noise1 = np.random.randn(height, width) * 20  # 高频噪声
    noise2 = np.random.randn(height//4, width//4)  # 低频噪声
    noise2 = np.repeat(np.repeat(noise2, 4, axis=0), 4, axis=1)[:height, :width] * 40

    data = np.clip(pattern + noise1 + noise2, 0, 255).astype(np.uint8)
    return data

def defect_8_debian_bug(width: int = IMG_WIDTH, height: int = IMG_HEIGHT) -> np.ndarray:
    """缺陷8: Debian OpenSSL漏洞模拟 (种子空间极小) - 更明显的条纹"""
    print("生成缺陷8: Debian OpenSSL漏洞模拟...")
    data = np.zeros((height, width), dtype=np.uint8)

    # 模拟极有限的种子空间
    limited_seeds = list(range(32))  # 只有32个可能的种子！

    # 每行使用相同的种子，创建明显的水平条纹
    for i in range(height):
        seed = limited_seeds[i % len(limited_seeds)]
        np.random.seed(seed)

        # 为每行生成类似但略有变化的模式
        base_pattern = np.random.randint(0, 256, width // 4)
        # 重复模式
        row_pattern = np.tile(base_pattern, 4)[:width]

        # 添加少量行内变化
        row_variation = np.random.randint(-10, 11, width)
        data[i, :] = np.clip(row_pattern + row_variation, 0, 255)

    return data

def generate_histogram(data: np.ndarray, filename: str, title: str):
    """生成并保存高清直方图"""
    fig = plt.figure(figsize=HISTOGRAM_SIZE, dpi=DPI//2)

    # 创建网格布局
    gs = fig.add_gridspec(2, 3, height_ratios=[2, 1], width_ratios=[1, 1, 0.5])

    # 1. 显示大图像
    ax1 = fig.add_subplot(gs[0, :2])
    im = ax1.imshow(data, cmap='gray', interpolation='nearest', aspect='auto')
    ax1.set_title(f"{title}\n图像预览", fontsize=20, fontweight='bold', pad=15)
    ax1.axis('off')
    plt.colorbar(im, ax=ax1, fraction=0.046, pad=0.04)

    # 2. 显示直方图
    ax2 = fig.add_subplot(gs[0, 2])
    hist, bins = np.histogram(data.flatten(), bins=64, range=(0, 255), density=True)
    ax2.bar(bins[:-1], hist, width=bins[1]-bins[0], color='steelblue', alpha=0.8, edgecolor='black')
    ax2.set_title("灰度值分布", fontsize=16, fontweight='bold')
    ax2.set_xlabel("灰度值", fontsize=12)
    ax2.set_ylabel("频率", fontsize=12)
    ax2.grid(True, alpha=0.3)
    ax2.tick_params(labelsize=10)

    # 3. 显示统计信息
    ax3 = fig.add_subplot(gs[1, 0])
    ax3.axis('off')

    # 计算统计信息
    mean_val = data.mean()
    std_val = data.std()
    min_val = data.min()
    max_val = data.max()
    entropy_val = analyze_entropy(data)

    stats_text = f"""
    统计摘要:
    ─────────────────
    均值: {mean_val:7.2f}
    标准差: {std_val:6.2f}
    最小值: {min_val:7.0f}
    最大值: {max_val:7.0f}
    熵值: {entropy_val:7.2f}
    分辨率: {data.shape[1]}×{data.shape[0]}
    """

    ax3.text(0.05, 0.95, stats_text, fontsize=14, fontfamily='monospace',
             verticalalignment='top', transform=ax3.transAxes,
             bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.8))

    # 4. 显示图像片段（放大细节）
    ax4 = fig.add_subplot(gs[1, 1])
    # 取中心区域的64x64像素
    center_h, center_w = data.shape[0]//2, data.shape[1]//2
    crop_size = 64
    crop = data[center_h-crop_size//2:center_h+crop_size//2,
                center_w-crop_size//2:center_w+crop_size//2]
    ax4.imshow(crop, cmap='gray', interpolation='nearest')
    ax4.set_title(f"中心区域{crop_size}×{crop_size}放大", fontsize=14, fontweight='bold')
    ax4.axis('off')

    # 5. 显示累积分布
    ax5 = fig.add_subplot(gs[1, 2])
    hist_cum = np.cumsum(hist) * (bins[1] - bins[0])
    ax5.plot(bins[:-1], hist_cum, 'r-', linewidth=2)
    ax5.fill_between(bins[:-1], hist_cum, alpha=0.3, color='red')
    ax5.set_title("累积分布", fontsize=14, fontweight='bold')
    ax5.set_xlabel("灰度值", fontsize=10)
    ax5.set_ylabel("累积频率", fontsize=10)
    ax5.grid(True, alpha=0.3)
    ax5.tick_params(labelsize=9)

    plt.suptitle(f"{title} - 详细分析", fontsize=24, fontweight='bold', y=1.02)
    plt.tight_layout()
    plt.savefig(f"images_hd/{filename}", dpi=DPI, bbox_inches='tight',
                facecolor='white', edgecolor='none')
    plt.close()
    print(f"已保存高清分析图: {filename}")

def analyze_entropy(data: np.ndarray) -> float:
    """计算图像的熵（信息熵）"""
    hist, _ = np.histogram(data.flatten(), bins=256, range=(0, 255), density=True)
    hist = hist[hist > 0]  # 移除零值
    entropy = -np.sum(hist * np.log2(hist))
    return entropy

def generate_comparison_mosaic():
    """生成高清对比马赛克图"""
    print("\n生成高清对比马赛克图...")

    images_info = [
        ("01_true_random_hd.png", "真随机数", "理想随机性"),
        ("02_pseudo_random_hd.png", "伪随机数", "良好随机性"),
        ("03_defect_periodic_stripes_hd.png", "周期性条纹", "周期性问题"),
        ("04_defect_block_patterns_hd.png", "块状图案", "高位比特问题"),
        ("05_defect_correlated_bits_hd.png", "比特相关", "相关性缺陷"),
        ("06_defect_biased_distribution_hd.png", "有偏分布", "分布偏差"),
        ("07_defect_low_entropy_hd.png", "低熵", "多样性不足"),
        ("08_defect_repeating_patterns_hd.png", "重复模式", "模式重复"),
        ("09_defect_structured_noise_hd.png", "结构化噪声", "几何结构"),
        ("10_defect_debian_bug_hd.png", "Debian漏洞", "种子空间极小")
    ]

    # 创建大图
    fig = plt.figure(figsize=(30, 24), dpi=DPI//2)

    # 创建网格
    n_rows = 4
    n_cols = 5

    for idx, (img_file, title, subtitle) in enumerate(images_info):
        row = idx // n_cols
        col = idx % n_cols

        ax = fig.add_subplot(n_rows, n_cols, idx + 1)

        try:
            img_path = f"images_hd/{img_file}"
            if os.path.exists(img_path):
                img = plt.imread(img_path)
                if img.ndim == 3 and img.shape[2] == 4:  # RGBA
                    img = img[:, :, :3]  # 移除alpha通道
                elif img.ndim == 3 and img.shape[2] == 3:  # RGB
                    img = np.mean(img, axis=2)  # 转换为灰度

                ax.imshow(img, cmap='gray', interpolation='nearest')
                ax.set_title(f"{title}\n{subtitle}", fontsize=14, fontweight='bold', pad=10)
            else:
                ax.text(0.5, 0.5, f"未找到\n{img_file}", ha='center', va='center', fontsize=12)
        except Exception as e:
            ax.text(0.5, 0.5, f"加载错误\n{str(e)[:30]}...", ha='center', va='center', fontsize=10)

        ax.axis('off')

    # 隐藏多余的子图
    for idx in range(len(images_info), n_rows * n_cols):
        ax = fig.add_subplot(n_rows, n_cols, idx + 1)
        ax.axis('off')

    plt.suptitle("随机数质量可视化对比大全\n(1024×1024分辨率，DPI=300)",
                 fontsize=32, fontweight='bold', y=1.02)
    plt.tight_layout()

    # 保存高清马赛克图
    mosaic_path = "images_hd/11_comparison_mosaic_hd.png"
    plt.savefig(mosaic_path, dpi=DPI, bbox_inches='tight',
                facecolor='white', edgecolor='none')
    plt.close()

    print(f"已保存高清马赛克对比图: {mosaic_path}")

def generate_individual_zoom_images():
    """为每个类型生成放大细节图"""
    print("\n生成放大细节图...")

    types = [
        ("真随机数", generate_true_random(512, 512)),  # 小尺寸用于细节
        ("伪随机数", generate_pseudo_random(512, 512, 42)),
        ("周期性条纹", defect_1_periodic_stripes(512, 512))
    ]

    for name, data in types:
        fig = plt.figure(figsize=(20, 10), dpi=DPI//2)

        # 全图
        ax1 = fig.add_subplot(2, 4, (1, 2))
        ax1.imshow(data, cmap='gray', interpolation='nearest')
        ax1.set_title(f"{name}\n全图 (512×512)", fontsize=16, fontweight='bold')
        ax1.axis('off')

        # 四个放大区域
        regions = [
            (0, 0, "左上角"),
            (0, data.shape[1]-128, "右上角"),
            (data.shape[0]-128, 0, "左下角"),
            (data.shape[0]-128, data.shape[1]-128, "右下角")
        ]

        for i, (y, x, region_name) in enumerate(regions, 2):
            ax = fig.add_subplot(2, 4, i+2)
            zoom = data[y:y+128, x:x+128]
            ax.imshow(zoom, cmap='gray', interpolation='nearest')
            ax.set_title(f"{region_name}\n128×128放大", fontsize=12, fontweight='bold')
            ax.axis('off')

            # 添加像素网格（每隔8像素）
            for grid_x in range(0, 129, 8):
                ax.axvline(x=grid_x, color='red', alpha=0.3, linewidth=0.5)
            for grid_y in range(0, 129, 8):
                ax.axhline(y=grid_y, color='red', alpha=0.3, linewidth=0.5)

        plt.suptitle(f"{name} - 多区域放大细节", fontsize=20, fontweight='bold', y=1.05)
        plt.tight_layout()

        # 保存
        safe_name = name.replace(' ', '_').replace('(', '').replace(')', '')
        zoom_path = f"images_hd/12_{safe_name}_zoom_details.png"
        plt.savefig(zoom_path, dpi=DPI, bbox_inches='tight',
                    facecolor='white', edgecolor='none')
        plt.close()
        print(f"已保存放大细节图: {zoom_path}")

def main():
    """主函数：生成所有高清图像"""
    print("=" * 80)
    print("随机数可视化生成器 - 高清大图版本")
    print(f"图像尺寸: {IMG_WIDTH}×{IMG_HEIGHT}, DPI: {DPI}")
    print("=" * 80)

    # 生成所有基础图像
    print("\n1. 生成基础图像...")

    # 1. 真随机数
    true_random = generate_true_random(IMG_WIDTH, IMG_HEIGHT)
    save_image(true_random, "01_true_random_hd.png", "真随机数 (加密安全)")
    generate_histogram(true_random, "01_true_random_analysis_hd.png", "真随机数")

    # 2. 伪随机数
    pseudo_random = generate_pseudo_random(IMG_WIDTH, IMG_HEIGHT, seed=42)
    save_image(pseudo_random, "02_pseudo_random_hd.png", "伪随机数 (确定性算法)")
    generate_histogram(pseudo_random, "02_pseudo_random_analysis_hd.png", "伪随机数")

    # 3-10. 各种缺陷
    defects_generators = [
        (defect_1_periodic_stripes, "03_defect_periodic_stripes_hd.png", "缺陷1: 周期性条纹"),
        (defect_2_block_patterns, "04_defect_block_patterns_hd.png", "缺陷2: 块状图案"),
        (defect_3_correlated_bits, "05_defect_correlated_bits_hd.png", "缺陷3: 比特相关"),
        (defect_4_biased_distribution, "06_defect_biased_distribution_hd.png", "缺陷4: 有偏分布"),
        (defect_5_low_entropy, "07_defect_low_entropy_hd.png", "缺陷5: 低熵"),
        (defect_6_repeating_patterns, "08_defect_repeating_patterns_hd.png", "缺陷6: 重复模式"),
        (defect_7_structured_noise, "09_defect_structured_noise_hd.png", "缺陷7: 结构化噪声"),
        (defect_8_debian_bug, "10_defect_debian_bug_hd.png", "缺陷8: Debian OpenSSL漏洞")
    ]

    for i, (generator, filename, title) in enumerate(defects_generators, 3):
        data = generator(IMG_WIDTH, IMG_HEIGHT)
        save_image(data, filename, title)
        analysis_filename = filename.replace('.png', '_analysis_hd.png')
        generate_histogram(data, analysis_filename, title)

    print("\n2. 生成综合对比图...")
    # 生成对比马赛克
    generate_comparison_mosaic()

    print("\n3. 生成放大细节图...")
    # 生成放大细节图
    generate_individual_zoom_images()

    print("\n" + "=" * 80)
    print("所有高清图像生成完成！")
    print(f"输出目录: {os.path.abspath('images_hd')}")
    print("=" * 80)

    # 生成统计报告
    generate_statistics_report()

def generate_statistics_report():
    """生成详细的统计分析报告"""
    print("\n" + "=" * 80)
    print("随机数质量统计分析报告")
    print("=" * 80)

    # 收集所有图像的数据
    image_types = [
        ("真随机数", "01_true_random_hd.png"),
        ("伪随机数", "02_pseudo_random_hd.png"),
        ("周期性条纹", "03_defect_periodic_stripes_hd.png"),
        ("块状图案", "04_defect_block_patterns_hd.png"),
        ("比特相关", "05_defect_correlated_bits_hd.png"),
        ("有偏分布", "06_defect_biased_distribution_hd.png"),
        ("低熵", "07_defect_low_entropy_hd.png"),
        ("重复模式", "08_defect_repeating_patterns_hd.png"),
        ("结构化噪声", "09_defect_structured_noise_hd.png"),
        ("Debian漏洞", "10_defect_debian_bug_hd.png")
    ]

    print(f"\n{'类型':<20} {'均值':<8} {'标准差':<10} {'熵':<8} {'最小值':<8} {'最大值':<8} {'动态范围':<10}")
    print("-" * 90)

    statistics = []
    for name, file in image_types:
        try:
            img_path = f"images_hd/{file}"
            if os.path.exists(img_path):
                img = plt.imread(img_path)
                if img.ndim == 3:
                    if img.shape[2] == 4:
                        img = img[:, :, :3]  # 移除alpha通道
                    img = np.mean(img, axis=2)  # 转换为灰度

                # 归一化到0-255
                if img.max() <= 1.0:
                    img = (img * 255).astype(np.uint8)
                else:
                    img = img.astype(np.uint8)

                mean_val = img.mean()
                std_val = img.std()
                min_val = img.min()
                max_val = img.max()
                dynamic_range = max_val - min_val
                entropy_val = analyze_entropy(img)

                statistics.append({
                    'name': name,
                    'mean': mean_val,
                    'std': std_val,
                    'entropy': entropy_val,
                    'min': min_val,
                    'max': max_val,
                    'dynamic_range': dynamic_range
                })

                print(f"{name:<20} {mean_val:<8.1f} {std_val:<10.1f} {entropy_val:<8.2f} "
                      f"{min_val:<8.0f} {max_val:<8.0f} {dynamic_range:<10.0f}")
        except Exception as e:
            print(f"{name:<20} 错误: {str(e)[:40]}")

    # 生成总结
    print("\n" + "=" * 80)
    print("分析总结：")
    print("=" * 80)

    if statistics:
        # 按熵值排序
        sorted_stats = sorted(statistics, key=lambda x: x['entropy'], reverse=True)

        print("\n熵值排名（越高越好）：")
        for i, stat in enumerate(sorted_stats[:5], 1):
            print(f"  {i:2}. {stat['name']:<18} 熵值: {stat['entropy']:.2f}")

        print("\n标准差排名（接近73.9为理想）：")
        ideal_std = 73.9  # 均匀分布U(0,255)的标准差
        sorted_std = sorted(statistics, key=lambda x: abs(x['std'] - ideal_std))
        for i, stat in enumerate(sorted_std[:3], 1):
            deviation = abs(stat['std'] - ideal_std)
            print(f"  {i:2}. {stat['name']:<18} 标准差: {stat['std']:.1f} (偏差: {deviation:.1f})")

        print(f"\n理想均匀分布U(0,255)的参考值：")
        print(f"  理论均值: 127.5")
        print(f"  理论标准差: 73.9 (≈√(255²/12))")
        print(f"  最大熵值: 8.0 (log₂(256))")
        print(f"  动态范围: 255")

    # 保存统计报告到文件
    report_path = "images_hd/statistics_report.txt"
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("随机数质量统计分析报告\n")
        f.write("=" * 60 + "\n\n")

        f.write("图像质量评估标准：\n")
        f.write("1. 熵值 > 7.5: 优秀随机性\n")
        f.write("2. 熵值 7.0-7.5: 良好随机性\n")
        f.write("3. 熵值 6.0-7.0: 一般随机性\n")
        f.write("4. 熵值 < 6.0: 较差随机性\n")
        f.write("5. 标准差接近73.9: 分布均匀\n")
        f.write("6. 动态范围接近255: 充分利用值域\n\n")

        f.write("各类型统计结果：\n")
        f.write("-" * 90 + "\n")
        f.write(f"{'类型':<20} {'均值':<8} {'标准差':<10} {'熵':<8} {'动态范围':<10}\n")
        f.write("-" * 90 + "\n")

        for stat in statistics:
            f.write(f"{stat['name']:<20} {stat['mean']:<8.1f} {stat['std']:<10.1f} "
                   f"{stat['entropy']:<8.2f} {stat['dynamic_range']:<10.0f}\n")

    print(f"\n详细报告已保存至: {report_path}")

if __name__ == "__main__":
    main()
