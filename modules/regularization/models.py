# -*- coding: utf-8 -*-
"""
建筑物规整化神经网络模型定义

包含:
- Encoder: 编码器网络，提取 RGB + Mask 的特征
- GeneratorResNet: 生成器网络，基于 ResNet 残差块生成规整化掩膜
- Discriminator: 判别器网络（训练时使用）

来源: projectRegularization
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


def weights_init_normal(m):
    """权重初始化"""
    classname = m.__class__.__name__
    if classname.find("Conv") != -1:
        torch.nn.init.normal_(m.weight.data, 0.0, 0.02)
        if hasattr(m, "bias") and m.bias is not None:
            torch.nn.init.constant_(m.bias.data, 0.0)
    elif classname.find("BatchNorm2d") != -1:
        torch.nn.init.normal_(m.weight.data, 1.0, 0.02)
        torch.nn.init.constant_(m.bias.data, 0.0)


class ResidualBlock(nn.Module):
    """残差块"""
    def __init__(self, in_features):
        super(ResidualBlock, self).__init__()

        self.block = nn.Sequential(
            nn.Conv2d(in_features, in_features, 3, stride=1, padding=1),
            nn.InstanceNorm2d(in_features),
            nn.ReLU(inplace=True),
            nn.Conv2d(in_features, in_features, 3, stride=1, padding=1),
            nn.InstanceNorm2d(in_features),
            nn.ReLU(inplace=True),
        )

    def forward(self, x):
        return x + self.block(x)


class GeneratorResNet(nn.Module):
    """
    生成器网络 - 基于 ResNet 残差块
    
    输入: Encoder 输出的特征图 (256 通道)
    输出: 2 通道的分割结果 (背景/前景)
    """
    def __init__(self, num_residual_blocks=8, in_features=256):
        super(GeneratorResNet, self).__init__()

        out_features = in_features

        model = []

        # 残差块
        for _ in range(num_residual_blocks):
            model += [ResidualBlock(out_features)]

        # 上采样
        for _ in range(2):
            out_features //= 2
            model += [
                nn.Upsample(scale_factor=2),
                nn.Conv2d(in_features, out_features, 3, stride=1, padding=1),
                nn.InstanceNorm2d(out_features),
                nn.ReLU(inplace=True),
                nn.Conv2d(out_features, out_features, 3, stride=1, padding=1),
                nn.InstanceNorm2d(out_features),
                nn.ReLU(inplace=True),
                nn.Conv2d(out_features, out_features, 3, stride=1, padding=1),
                nn.InstanceNorm2d(out_features),
                nn.ReLU(inplace=True),
            ]
            in_features = out_features

        # 输出层
        model += [nn.Conv2d(out_features, 2, 7, stride=1, padding=3), nn.Sigmoid()]

        self.model = nn.Sequential(*model)

    def forward(self, feature_map):
        x = self.model(feature_map)
        return x


class Encoder(nn.Module):
    """
    编码器网络
    
    输入: RGB 图像 (3通道) + Mask (2通道 one-hot)
    输出: 256 通道特征图 (1/4 分辨率)
    """
    def __init__(self, channels=3+2):
        super(Encoder, self).__init__()

        # 初始卷积块
        out_features = 64
        model = [
            nn.Conv2d(channels, out_features, 7, stride=1, padding=3),
            nn.InstanceNorm2d(out_features),
            nn.ReLU(inplace=True),
        ]
        in_features = out_features

        # 下采样
        for _ in range(2):
            out_features *= 2
            model += [
                nn.Conv2d(in_features, out_features, 3, stride=1, padding=1),
                nn.InstanceNorm2d(out_features),
                nn.ReLU(inplace=True),
                nn.Conv2d(out_features, out_features, 3, stride=1, padding=1),
                nn.InstanceNorm2d(out_features),
                nn.ReLU(inplace=True),
                nn.MaxPool2d(2, stride=2),
            ]
            in_features = out_features

        self.model = nn.Sequential(*model)

    def forward(self, arguments):
        """
        Args:
            arguments: [rgb_tensor, mask_tensor] 列表
                - rgb_tensor: (B, 3, H, W) 归一化到 [0, 1]
                - mask_tensor: (B, 2, H, W) one-hot 编码
        """
        x = torch.cat(arguments, dim=1)
        x = self.model(x)
        return x


class Discriminator(nn.Module):
    """
    判别器网络（训练时使用）
    
    输入: 2 通道掩膜
    输出: 真/假判别
    """
    def __init__(self):
        super(Discriminator, self).__init__()

        channels = 2
        out_channels = 2

        def discriminator_block(in_filters, out_filters, normalize=True):
            """判别器下采样块"""
            layers = [nn.Conv2d(in_filters, out_filters, 3, stride=1, padding=1)]
            if normalize:
                layers.append(nn.InstanceNorm2d(out_filters))
            layers.append(nn.ReLU())

            layers.append(nn.Conv2d(out_filters, out_filters, 3, stride=1, padding=1))
            if normalize:
                layers.append(nn.InstanceNorm2d(out_filters))
            layers.append(nn.ReLU())
            layers.append(nn.MaxPool2d(2, stride=2))
            return layers

        self.model = nn.Sequential(
            *discriminator_block(channels, 64, normalize=False),
            *discriminator_block(64, 128),
            *discriminator_block(128, 256),
            *discriminator_block(256, 512),
            nn.Conv2d(512, out_channels, 3, padding=1),
            nn.Sigmoid()
        )

    def forward(self, img):
        img = self.model(img)
        return img
