"""
XMind解析器

用于解析XMind格式的思维导图文件，提取需求文档信息。
支持：
- 读取.xmind文件
- 解析思维导图结构
- 提取节点文本和层级关系
- 转换为结构化数据
"""

import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field


@dataclass
class XMindNode:
    """XMind节点数据类"""
    
    text: str
    """节点文本内容"""
    
    level: int
    """节点层级（0表示根节点）"""
    
    children: List['XMindNode'] = field(default_factory=list)
    """子节点列表"""
    
    parent: Optional['XMindNode'] = None
    """父节点"""
    
    notes: Optional[str] = None
    """节点备注"""
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "text": self.text,
            "level": self.level,
            "children": [child.to_dict() for child in self.children],
            "notes": self.notes
        }
    
    def get_all_text(self) -> str:
        """获取节点及其所有子节点的文本"""
        texts = [self.text]
        for child in self.children:
            texts.append(child.get_all_text())
        return "\n".join(texts)
    
    def find_by_text(self, keyword: str) -> List['XMindNode']:
        """根据文本关键词查找节点"""
        results = []
        if keyword.lower() in self.text.lower():
            results.append(self)
        for child in self.children:
            results.extend(child.find_by_text(keyword))
        return results


@dataclass
class XMindDocument:
    """XMind文档数据类"""
    
    title: str
    """文档标题"""
    
    root_node: XMindNode
    """根节点"""
    
    sheet_name: str = "Sheet 1"
    """工作表名称"""
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "title": self.title,
            "sheet_name": self.sheet_name,
            "root_node": self.root_node.to_dict()
        }
    
    def get_all_text(self) -> str:
        """获取文档的所有文本"""
        return self.root_node.get_all_text()
    
    def extract_requirements(self) -> List[Dict[str, Any]]:
        """
        提取需求信息
        
        Returns:
            需求列表，每个需求包含标题和描述
        """
        requirements = []
        
        # 查找包含"需求"、"功能"、"特性"等关键词的节点
        requirement_nodes = self.root_node.find_by_text("需求")
        requirement_nodes.extend(self.root_node.find_by_text("功能"))
        requirement_nodes.extend(self.root_node.find_by_text("特性"))
        
        for node in requirement_nodes:
            req = {
                "title": node.text,
                "description": node.get_all_text(),
                "level": node.level
            }
            requirements.append(req)
        
        return requirements


class XMindParser:
    """
    XMind文件解析器
    
    解析.xmind格式的思维导图文件，提取结构化数据。
    """
    
    def __init__(self):
        """初始化解析器"""
        self.namespace = {
            'xmap': 'urn:xmind:xmap:xmlns:content:2.0',
            'xhtml': 'http://www.w3.org/1999/xhtml'
        }
    
    def parse(self, file_path: str | Path) -> XMindDocument:
        """
        解析XMind文件
        
        Args:
            file_path: XMind文件路径
            
        Returns:
            XMindDocument对象
            
        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 文件格式错误
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        if not file_path.suffix.lower() == '.xmind':
            raise ValueError(f"文件格式错误，期望.xmind文件: {file_path}")
        
        # 解压.xmind文件（实际是ZIP格式）
        with zipfile.ZipFile(file_path, 'r') as zip_ref:
            # 读取content.xml文件
            content_xml = None
            for name in zip_ref.namelist():
                if name.endswith('content.xml'):
                    content_xml = zip_ref.read(name)
                    break
            
            if content_xml is None:
                raise ValueError("无法找到content.xml文件")
            
            # 解析XML
            root = ET.fromstring(content_xml)
            
            # 提取工作表信息
            sheet = root.find('.//xmap:sheet', self.namespace)
            sheet_name = sheet.get('id', 'Sheet 1') if sheet is not None else 'Sheet 1'
            
            # 提取主题信息
            topic = root.find('.//xmap:topic', self.namespace)
            if topic is None:
                raise ValueError("无法找到主题节点")
            
            # 构建节点树
            root_node = self._parse_node(topic, level=0)
            
            # 提取标题
            title = root_node.text or "未命名文档"
            
            return XMindDocument(
                title=title,
                root_node=root_node,
                sheet_name=sheet_name
            )
    
    def _parse_node(self, element: ET.Element, level: int = 0) -> XMindNode:
        """
        解析XML节点
        
        Args:
            element: XML元素
            level: 节点层级
            
        Returns:
            XMindNode对象
        """
        # 提取标题
        title_elem = element.find('xmap:title', self.namespace)
        text = title_elem.text if title_elem is not None else ""
        
        # 提取备注
        notes_elem = element.find('xmap:notes', self.namespace)
        notes = None
        if notes_elem is not None:
            notes_content = notes_elem.find('xhtml:div', self.namespace)
            if notes_content is not None and notes_content.text:
                notes = notes_content.text
        
        # 创建节点
        node = XMindNode(text=text, level=level, notes=notes)
        
        # 递归解析子节点
        children_elem = element.find('xmap:children', self.namespace)
        if children_elem is not None:
            for topic in children_elem.findall('xmap:topics/xmap:topic', self.namespace):
                child_node = self._parse_node(topic, level=level + 1)
                child_node.parent = node
                node.children.append(child_node)
        
        return node
    
    def parse_to_text(self, file_path: str | Path) -> str:
        """
        解析XMind文件并返回纯文本
        
        Args:
            file_path: XMind文件路径
            
        Returns:
            纯文本内容
        """
        doc = self.parse(file_path)
        return doc.get_all_text()
    
    def parse_to_markdown(self, file_path: str | Path) -> str:
        """
        解析XMind文件并转换为Markdown格式
        
        Args:
            file_path: XMind文件路径
            
        Returns:
            Markdown格式文本
        """
        doc = self.parse(file_path)
        return self._node_to_markdown(doc.root_node)
    
    def _node_to_markdown(self, node: XMindNode, level: int = 0) -> str:
        """
        将节点转换为Markdown格式
        
        Args:
            node: XMind节点
            level: 缩进级别
            
        Returns:
            Markdown文本
        """
        indent = '  ' * level
        lines = [f"{indent}- {node.text}"]
        
        if node.notes:
            lines.append(f"{indent}  *备注: {node.notes}*")
        
        for child in node.children:
            lines.append(self._node_to_markdown(child, level + 1))
        
        return "\n".join(lines)
    
    def extract_flat_list(self, file_path: str | Path) -> List[str]:
        """
        提取所有节点的扁平列表
        
        Args:
            file_path: XMind文件路径
            
        Returns:
            节点文本列表
        """
        doc = self.parse(file_path)
        return self._extract_flat_text(doc.root_node)
    
    def _extract_flat_text(self, node: XMindNode) -> List[str]:
        """
        递归提取节点文本
        
        Args:
            node: XMind节点
            
        Returns:
            文本列表
        """
        texts = [node.text]
        for child in node.children:
            texts.extend(self._extract_flat_text(child))
        return texts
