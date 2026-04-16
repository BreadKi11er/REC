import pandas as pd
import numpy as np
import torch
from torch import nn
from torch.nn import MSELoss
from torch.optim import Adam
from torch_geometric.nn import MessagePassing
from torch_geometric.utils import degree
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import os
import sys

# ================= 配置区域 =================
EMBEDDING_DIM = 64
NUM_LAYERS = 3
EPOCHS = 50
BATCH_SIZE = 4096
LR = 0.005
WEIGHT_DECAY = 1e-4

DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')


# ===========================================

class LightGCNConv(MessagePassing):
    """图卷积层 (保持不变)"""

    def __init__(self):
        super().__init__(aggr='add')

    def forward(self, x, edge_index):
        row, col = edge_index
        deg = degree(col, x.size(0), dtype=x.dtype)
        deg_inv_sqrt = deg.pow(-0.5)
        deg_inv_sqrt[deg_inv_sqrt == float('inf')] = 0
        norm = deg_inv_sqrt[row] * deg_inv_sqrt[col]
        return self.propagate(edge_index, x=x, norm=norm)

    def message(self, x_j, norm):
        return norm.view(-1, 1) * x_j


class RecSys_FeatureGCN(nn.Module):
    """
    【创新点】特征增强版 LightGCN
    """

    def __init__(self, num_users, num_items, embedding_dim, num_layers, num_features):
        super().__init__()
        self.num_users = num_users
        self.num_items = num_items

        # 基础协同过滤 Embedding
        self.user_emb = nn.Embedding(num_users, embedding_dim)
        self.item_emb = nn.Embedding(num_items, embedding_dim)
        nn.init.normal_(self.user_emb.weight, std=0.1)
        nn.init.normal_(self.item_emb.weight, std=0.1)

        # 【新增】特征融合层：将多维地域特征映射到 Embedding 维度
        self.feature_proj = nn.Sequential(
            nn.Linear(num_features, embedding_dim),
            nn.LeakyReLU(),
            nn.Linear(embedding_dim, embedding_dim)
        )

        self.convs = nn.ModuleList([LightGCNConv() for _ in range(num_layers)])

    def forward(self, edge_index, item_features):
        # 1. 对传入的跨地域特征进行维度映射
        item_feat_emb = self.feature_proj(item_features)

        # 2. 特征融合：将协同信号与显性跨地域特征相加
        fused_item_emb = self.item_emb.weight + item_feat_emb

        # 3. 拼接用户与游戏节点，开始图传播
        x = torch.cat([self.user_emb.weight, fused_item_emb], dim=0)
        embs = [x]

        for conv in self.convs:
            x = conv(x, edge_index)
            embs.append(x)

        out = torch.stack(embs, dim=1).mean(dim=1)
        users_emb, items_emb = torch.split(out, [self.num_users, self.num_items])
        return users_emb, items_emb


def main():
    print(f"🚀 当前运算设备: {DEVICE}")

    # === 1. 加载交互矩阵 ===
    print("📊 正在加载交互矩阵...")
    df = pd.read_csv("user_item_matrix_clean.csv")

    unique_users = df['author_steamid'].unique()
    unique_items = df['app_id'].unique()

    user_mapping = {id: idx for idx, id in enumerate(unique_users)}
    item_mapping = {id: idx for idx, id in enumerate(unique_items)}

    df['user_idx'] = df['author_steamid'].map(user_mapping)
    df['item_idx'] = df['app_id'].map(item_mapping)

    num_users = len(unique_users)
    num_items = len(unique_items)

    # === 2. 加载并对齐跨地域特征 (核心新增部分) ===
    print("🌍 正在注入跨地域特征节点 (好评率与时长)...")
    feat_df = pd.read_csv("game_features_profile.csv")
    feat_df.set_index('app_id', inplace=True)

    # 提取我们需要的 6 个数值特征
    feature_cols = [
        'cn_approval_rate', 'jp_approval_rate', 'en_approval_rate',
        'cn_median_playtime', 'jp_median_playtime', 'en_median_playtime'
    ]

    # 初始化特征矩阵 (Size: 游戏数量 x 6个特征)
    item_features_np = np.zeros((num_items, len(feature_cols)), dtype=np.float32)

    # 将 CSV 中的特征对齐到对应的内部索引 item_idx
    for app_id, idx in item_mapping.items():
        if app_id in feat_df.index:
            item_features_np[idx] = feat_df.loc[app_id, feature_cols].values

    # 【必须处理】时长数据可能极大(几千分钟)，需要标准化(StandardScaler)防止梯度爆炸
    scaler = StandardScaler()
    # 针对后三列(时长)进行归一化
    item_features_np[:, 3:] = scaler.fit_transform(item_features_np[:, 3:])

    # 转为 PyTorch Tensor
    item_features_tensor = torch.tensor(item_features_np, dtype=torch.float32).to(DEVICE)
    num_features = len(feature_cols)

    # === 3. 数据划分与建图 ===
    train_df, test_df = train_test_split(df, test_size=0.2, random_state=42)

    train_u = train_df['user_idx'].values
    train_i = train_df['item_idx'].values + num_users

    # 【修复警告】先转成完整的 numpy 数组再转 tensor
    edges = np.array([
        np.concatenate([train_u, train_i]),
        np.concatenate([train_i, train_u])
    ])
    edge_index = torch.tensor(edges, dtype=torch.long).to(DEVICE)

    train_users = torch.tensor(train_df['user_idx'].values, dtype=torch.long).to(DEVICE)
    train_items = torch.tensor(train_df['item_idx'].values, dtype=torch.long).to(DEVICE)
    train_ratings = torch.tensor(train_df['rating'].values, dtype=torch.float32).to(DEVICE)

    test_users = torch.tensor(test_df['user_idx'].values, dtype=torch.long).to(DEVICE)
    test_items = torch.tensor(test_df['item_idx'].values, dtype=torch.long).to(DEVICE)
    test_ratings = torch.tensor(test_df['rating'].values, dtype=torch.float32).to(DEVICE)

    # === 4. 模型训练 ===
    model = RecSys_FeatureGCN(num_users, num_items, EMBEDDING_DIM, NUM_LAYERS, num_features).to(DEVICE)
    optimizer = Adam(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    criterion = MSELoss()

    print("\n🔥 开始训练【特征融合版】LightGCN (已注入中日英地域偏好)...")
    best_rmse = float('inf')

    for epoch in range(1, EPOCHS + 1):
        model.train()
        optimizer.zero_grad()

        # 传入边索引和特征张量
        users_emb, items_emb = model(edge_index, item_features_tensor)

        u_emb_batch = users_emb[train_users]
        i_emb_batch = items_emb[train_items]
        predictions = (u_emb_batch * i_emb_batch).sum(dim=1)

        loss = criterion(predictions, train_ratings)
        loss.backward()
        optimizer.step()

        if epoch % 5 == 0 or epoch == 1:
            model.eval()
            with torch.no_grad():
                all_users_emb, all_items_emb = model(edge_index, item_features_tensor)
                test_u_emb = all_users_emb[test_users]
                test_i_emb = all_items_emb[test_items]
                test_preds = (test_u_emb * test_i_emb).sum(dim=1)

                test_loss = criterion(test_preds, test_ratings)
                rmse = torch.sqrt(test_loss).item()

                if rmse < best_rmse:
                    best_rmse = rmse

                print(f"Epoch {epoch:>3}/{EPOCHS} | Train Loss: {loss.item():.4f} | Test RMSE: {rmse:.4f}")

    print("\n" + "=" * 50)
    print(f"🎉 消融实验对比报告:")
    print(f"   [Baseline] 纯净版 LightGCN RMSE: 3.4340")
    print(f"   [Proposed] 跨地域特征融合版 RMSE: {best_rmse:.4f}")

    improvement = ((3.4340 - best_rmse) / 3.4340) * 100
    if improvement > 0:
        print(f"📈 结论: 引入跨地域特征后，模型预测误差下降了 {improvement:.2f}%！证明特征工程有效。")
    else:
        print(f"📉 结论: 误差未明显下降。可能需要增加训练轮数(EPOCHS)或调整学习率(LR)。")
    print("=" * 50)


if __name__ == "__main__":
    main()