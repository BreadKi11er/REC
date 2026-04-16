import pandas as pd
import numpy as np
import torch
from torch import nn
from torch.nn import MSELoss
from torch.optim import Adam
from torch_geometric.nn import MessagePassing
from torch_geometric.utils import degree
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error
import os
import sys

# ================= 配置区域 =================
EMBEDDING_DIM = 64  # 向量维度 (越大表达能力越强，但越容易过拟合)
NUM_LAYERS = 3  # LightGCN 传播层数 (学术界公认 3 层最佳)
EPOCHS = 50  # 训练轮数
BATCH_SIZE = 4096  # 批次大小
LR = 0.005  # 学习率
WEIGHT_DECAY = 1e-4  # L2正则化，防止过拟合

# 自动检测显卡，如果有显卡极速提效，没有就用 CPU
DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')


# ===========================================

class LightGCNConv(MessagePassing):
    """
    LightGCN 的核心图卷积层
    不使用非线性激活函数，不使用特征变换矩阵，极致轻量。
    数学公式: E^{(k+1)} = D^{-0.5} A D^{-0.5} E^{(k)}
    """

    def __init__(self):
        super().__init__(aggr='add')  # 使用加法聚合邻居信息

    def forward(self, x, edge_index):
        # 计算度矩阵 (Degree Matrix) 用于归一化
        row, col = edge_index
        deg = degree(col, x.size(0), dtype=x.dtype)
        deg_inv_sqrt = deg.pow(-0.5)
        deg_inv_sqrt[deg_inv_sqrt == float('inf')] = 0

        # 计算归一化系数 D^{-0.5} * D^{-0.5}
        norm = deg_inv_sqrt[row] * deg_inv_sqrt[col]

        # 消息传递与聚合
        return self.propagate(edge_index, x=x, norm=norm)

    def message(self, x_j, norm):
        return norm.view(-1, 1) * x_j


class RecSys_LightGCN(nn.Module):
    """
    完整的 LightGCN 推荐模型
    """

    def __init__(self, num_users, num_items, embedding_dim, num_layers):
        super().__init__()
        self.num_users = num_users
        self.num_items = num_items

        # 1. 初始化用户和游戏的 Embeddings (这是我们要机器学习的参数)
        self.user_emb = nn.Embedding(num_users, embedding_dim)
        self.item_emb = nn.Embedding(num_items, embedding_dim)
        nn.init.normal_(self.user_emb.weight, std=0.1)
        nn.init.normal_(self.item_emb.weight, std=0.1)

        # 2. 堆叠多个 LightGCN 层
        self.convs = nn.ModuleList([LightGCNConv() for _ in range(num_layers)])

    def forward(self, edge_index):
        # 将用户和游戏的 Embeddings 拼接在一起，作为图的初始节点特征
        x = torch.cat([self.user_emb.weight, self.item_emb.weight], dim=0)
        embs = [x]

        # 逐层图卷积，传播高阶协同信号
        for conv in self.convs:
            x = conv(x, edge_index)
            embs.append(x)

        # LightGCN 的精髓：将所有层的 Embedding 取平均
        out = torch.stack(embs, dim=1).mean(dim=1)

        # 将聚合后的特征拆分回 用户 和 游戏
        users_emb, items_emb = torch.split(out, [self.num_users, self.num_items])
        return users_emb, items_emb


def main():
    print(f"🚀 当前运算设备: {DEVICE}")

    file_path = "user_item_matrix_clean.csv"
    if not os.path.exists(file_path):
        print(f"❌ 找不到文件 {file_path}，请确认上一步特征工程代码已正确运行。")
        sys.exit()

    print("📊 正在加载交互矩阵...")
    df = pd.read_csv(file_path)

    # 1. ID 映射 (Mapping)
    # 深度学习不能直接用过大的真实 SteamID，需要映射到 0~N 的连续索引
    unique_users = df['author_steamid'].unique()
    unique_items = df['app_id'].unique()

    user_mapping = {id: idx for idx, id in enumerate(unique_users)}
    item_mapping = {id: idx for idx, id in enumerate(unique_items)}

    df['user_idx'] = df['author_steamid'].map(user_mapping)
    df['item_idx'] = df['app_id'].map(item_mapping)

    num_users = len(unique_users)
    num_items = len(unique_items)
    print(f"   -> 用户节点数: {num_users} | 游戏节点数: {num_items} | 交互边数: {len(df)}")

    # 2. 划分训练集和测试集
    train_df, test_df = train_test_split(df, test_size=0.2, random_state=42)

    # 3. 构建 PyTorch Geometric 所需的 edge_index (边索引)
    # 注意：异构图中，游戏节点的 ID 需要加上 num_users 的偏移量
    train_u = train_df['user_idx'].values
    train_i = train_df['item_idx'].values + num_users

    # LightGCN 需要无向图，所以要构建 双向边
    edge_index = torch.tensor([
        np.concatenate([train_u, train_i]),
        np.concatenate([train_i, train_u])
    ], dtype=torch.long).to(DEVICE)

    # 4. 准备训练数据 (用于计算 Loss)
    train_users = torch.tensor(train_df['user_idx'].values, dtype=torch.long).to(DEVICE)
    train_items = torch.tensor(train_df['item_idx'].values, dtype=torch.long).to(DEVICE)
    train_ratings = torch.tensor(train_df['rating'].values, dtype=torch.float32).to(DEVICE)

    test_users = torch.tensor(test_df['user_idx'].values, dtype=torch.long).to(DEVICE)
    test_items = torch.tensor(test_df['item_idx'].values, dtype=torch.long).to(DEVICE)
    test_ratings = torch.tensor(test_df['rating'].values, dtype=torch.float32).to(DEVICE)

    # 5. 初始化模型和优化器
    model = RecSys_LightGCN(num_users, num_items, EMBEDDING_DIM, NUM_LAYERS).to(DEVICE)
    optimizer = Adam(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    criterion = MSELoss()

    print("\n🔥 开始训练纯净版 LightGCN (不带地域特征)...")
    best_rmse = float('inf')

    for epoch in range(1, EPOCHS + 1):
        model.train()
        optimizer.zero_grad()

        # 前向传播：通过图网络获取融合了高阶协同信号的 Embeddings
        users_emb, items_emb = model(edge_index)

        # 取出训练集对应的 Embeddings
        u_emb_batch = users_emb[train_users]
        i_emb_batch = items_emb[train_items]

        # 点乘计算预测评分 (内积操作)
        predictions = (u_emb_batch * i_emb_batch).sum(dim=1)

        # 计算 MSE 损失
        loss = criterion(predictions, train_ratings)

        # 反向传播与优化
        loss.backward()
        optimizer.step()

        # --- 测试集评估 ---
        if epoch % 5 == 0 or epoch == 1:
            model.eval()
            with torch.no_grad():
                # 注意：测试集评估时，依然使用训练集构建的图来传播信息 (避免信息穿越)
                all_users_emb, all_items_emb = model(edge_index)

                test_u_emb = all_users_emb[test_users]
                test_i_emb = all_items_emb[test_items]
                test_preds = (test_u_emb * test_i_emb).sum(dim=1)

                test_loss = criterion(test_preds, test_ratings)
                rmse = torch.sqrt(test_loss).item()

                if rmse < best_rmse:
                    best_rmse = rmse

                print(f"Epoch {epoch:>3}/{EPOCHS} | Train Loss: {loss.item():.4f} | Test RMSE: {rmse:.4f}")

    print(f"\n🎉 训练完毕！纯净版 LightGCN 最佳测试 RMSE: {best_rmse:.4f}")
    print("💡 请记录下这个 RMSE 数值。我们下一步将把中日英特征节点加入图网络进行融合，看看能降低多少！")


if __name__ == "__main__":
    main()