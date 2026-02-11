"""
文档解析器

用于解析Word和PDF格式的文档，提取文本内容。
支持：
- 读取.docx文件（Word）
- 读取.pdf文件（PDF）
- 提取纯文本内容
- 保留文档结构信息
"""

from pathlib import Path
from typing import Union, Optional, List, Dict, Any
from dataclasses import dataclass

try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False


@dataclass
class DocumentContent:
    """文档内容数据类"""
    
    text: str
    """文档文本内容"""
    
    title: Optional[str] = None
    """文档标题"""
    
    metadata: Dict[str, Any] = None
    """文档元数据"""
    
    pages: List[str] = None
    """分页内容（PDF）"""
    
    paragraphs: List[str] = None
    """段落内容（Word）"""
    
    def __post_init__(self):
        """初始化默认值"""
        if self.metadata is None:
            self.metadata = {}
        if self.pages is None:
            self.pages = []
        if self.paragraphs is None:
            self.paragraphs = []
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "text": self.text,
            "title": self.title,
            "metadata": self.metadata,
            "pages": self.pages,
            "paragraphs": self.paragraphs
        }
    
    def get_word_count(self) -> int:
        """获取字数统计"""
        return len(self.text.split())
    
    def get_char_count(self) -> int:
        """获取字符数统计"""
        return len(self.text)


class DocumentParser:
    """
    文档解析器
    
    支持解析Word（.docx）和PDF（.pdf）格式的文档。
    """
    
    def __init__(self):
        """初始化解析器"""
        self._check_dependencies()
    
    def _check_dependencies(self):
        """检查依赖库是否安装"""
        if not DOCX_AVAILABLE:
            print("警告: python-docx未安装，无法解析Word文档")
            print("安装命令: pip install python-docx")
        
        if not PDF_AVAILABLE:
            print("警告: PyPDF2未安装，无法解析PDF文档")
            print("安装命令: pip install PyPDF2")
    
    def parse(self, file_path: Union[str, Path]) -> DocumentContent:
        """
        自动识别文件类型并解析
        
        Args:
            file_path: 文档文件路径
            
        Returns:
            DocumentContent对象
            
        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 不支持的文件格式
            ImportError: 缺少必要的依赖库
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        suffix = file_path.suffix.lower()
        
        if suffix == '.docx':
            return self.parse_docx(file_path)
        elif suffix == '.pdf':
            return self.parse_pdf(file_path)
        else:
            raise ValueError(
                f"不支持的文件格式: {suffix}。"
                f"支持的格式: .docx, .pdf"
            )
    
    def parse_docx(self, file_path: Union[str, Path]) -> DocumentContent:
        """
        解析Word文档
        
        Args:
            file_path: Word文档路径
            
        Returns:
            DocumentContent对象
            
        Raises:
            ImportError: python-docx未安装
        """
        if not DOCX_AVAILABLE:
            raise ImportError(
                "python-docx未安装，无法解析Word文档。"
                "请运行: pip install python-docx"
            )
        
        file_path = Path(file_path)
        doc = Document(file_path)
        
        # 提取段落文本
        paragraphs = []
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                paragraphs.append(text)
        
        # 提取标题（通常第一个段落或样式为Title的段落）
        title = None
        for para in doc.paragraphs:
            if para.style.name.startswith('Heading 1') or para.style.name == 'Title':
                title = para.text.strip()
                break
        
        if not title and paragraphs:
            title = paragraphs[0]
        
        # 提取表格文本
        tables_text = []
        for table in doc.tables:
            for row in table.rows:
                row_text = ' | '.join([cell.text.strip() for cell in row.cells])
                if row_text:
                    tables_text.append(row_text)
        
        # 合并所有文本
        all_text = '\n'.join(paragraphs + tables_text)
        
        # 提取元数据
        metadata = {
            "author": doc.core_properties.author,
            "created": str(doc.core_properties.created),
            "modified": str(doc.core_properties.modified),
            "pages": len(doc.paragraphs),
            "tables": len(doc.tables)
        }
        
        return DocumentContent(
            text=all_text,
            title=title,
            metadata=metadata,
            paragraphs=paragraphs
        )
    
    def parse_pdf(self, file_path: Union[str, Path]) -> DocumentContent:
        """
        解析PDF文档
        
        Args:
            file_path: PDF文档路径
            
        Returns:
            DocumentContent对象
            
        Raises:
            ImportError: PyPDF2未安装
        """
        if not PDF_AVAILABLE:
            raise ImportError(
                "PyPDF2未安装，无法解析PDF文档。"
                "请运行: pip install PyPDF2"
            )
        
        file_path = Path(file_path)
        
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            
            # 提取每页文本
            pages = []
            for page_num, page in enumerate(pdf_reader.pages):
                text = page.extract_text()
                if text.strip():
                    pages.append(text)
            
            # 合并所有文本
            all_text = '\n\n'.join(pages)
            
            # 提取元数据
            metadata = pdf_reader.metadata
            if metadata:
                metadata_dict = {
                    "author": metadata.get('/Author'),
                    "title": metadata.get('/Title'),
                    "creator": metadata.get('/Creator'),
                    "producer": metadata.get('/Producer'),
                    "pages": len(pdf_reader.pages)
                }
            else:
                metadata_dict = {"pages": len(pdf_reader.pages)}
            
            # 提取标题
            title = None
            if metadata:
                title = metadata.get('/Title')
            
            if not title and pages:
                # 尝试从第一页提取标题
                first_page_lines = pages[0].split('\n')
                for line in first_page_lines[:5]:
                    line = line.strip()
                    if line and len(line) < 100:
                        title = line
                        break
            
            return DocumentContent(
                text=all_text,
                title=title,
                metadata=metadata_dict,
                pages=pages
            )
    
    def parse_to_text(self, file_path: Union[str, Path]) -> str:
        """
        解析文档并返回纯文本
        
        Args:
            file_path: 文档文件路径
            
        Returns:
            纯文本内容
        """
        content = self.parse(file_path)
        return content.text
    
    def extract_requirements(self, file_path: Union[str, Path]) -> List[Dict[str, Any]]:
        """
        从文档中提取需求信息
        
        Args:
            file_path: 文档文件路径
            
        Returns:
            需求列表，每个需求包含标题和描述
        """
        content = self.parse(file_path)
        requirements = []
        
        # 简单的需求提取逻辑
        lines = content.text.split('\n')
        current_req = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 检查是否是需求标题（包含"需求"、"功能"、"特性"等关键词）
            if any(keyword in line for keyword in ['需求', '功能', '特性', 'Requirement']):
                if current_req:
                    requirements.append(current_req)
                current_req = {"title": line, "description": ""}
            elif current_req:
                current_req["description"] += line + "\n"
        
        if current_req:
            requirements.append(current_req)
        
        return requirements
    
    def get_document_info(self, file_path: Union[str, Path]) -> Dict[str, Any]:
        """
        获取文档基本信息
        
        Args:
            file_path: 文档文件路径
            
        Returns:
            文档信息字典
        """
        content = self.parse(file_path)
        file_path = Path(file_path)
        
        return {
            "file_name": file_path.name,
            "file_size": file_path.stat().st_size,
            "file_type": file_path.suffix,
            "title": content.title,
            "word_count": content.get_word_count(),
            "char_count": content.get_char_count(),
            "metadata": content.metadata
        }
