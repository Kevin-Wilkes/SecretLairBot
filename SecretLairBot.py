from bs4 import BeautifulSoup
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
import time
import sys
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QLineEdit,
    QVBoxLayout, QSplitter, QScrollArea, QFrame, QHBoxLayout
)
from PyQt6.QtGui import (QScreen, QFont, QPalette, QFontMetrics)
from PyQt6.QtCore import Qt

def loadProducts():
    baseurl = 'https://secretlair.wizards.com'
    url = 'https://secretlair.wizards.com/us/en/shopall'
    page = requests.get(url).text
    
    soup = BeautifulSoup(page, 'html.parser')

    productsURLs = []
    for link in soup.find_all('a'):
        data = link.get('href')
        if data is not None:
            if len(data) > 15 and data[:15] == '/us/en/product/':
                productsURLs.append(data)
    products = []
    for item in productsURLs:
        page = requests.get(baseurl + item).text
        soup = BeautifulSoup(page, 'html.parser')
    
        version = soup.find(id='product_editions_buy_button').find(id='select_edition')

        for link in version.find_all('a'):
            products.append(link.get('href').split('/')[-1])
    return products

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()

        # Stored committed products
        self.committedProducts = []   # list of tuples
        self.currentProduct = None

        # ---- Screen size ----
        screen = QApplication.primaryScreen()
        size = screen.size()
        w = int(size.width() * 0.65)
        h = int(size.height() * 0.65)
        self.resize(w, h)
        self.move((size.width() - w) // 2, (size.height() - h) // 2)

        self.setWindowTitle("Product Automation UI")

        # ===========================================================
        #                MAIN HORIZONTAL SPLITTER
        # ===========================================================
        main_splitter = QSplitter(Qt.Orientation.Horizontal)

        # ===========================================================
        #                       LEFT SIDE
        # ===========================================================
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)

        # ===========================================================
        #                TOP HALF OF LEFT SIDE
        # ===========================================================
        top_panel = QWidget()
        top_layout = QVBoxLayout(top_panel)

        # --- current product display ---
        self.currentProductLabel = QLabel("No product selected")
        self.currentProductLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.currentProductLabel.setMinimumHeight(60)
        
        # Get the system's default text-field background color
        pal = self.palette()
        default_bg = pal.color(QPalette.ColorRole.Base).name()

        self.currentProductLabelRatio = 0.40

        self.currentProductLabel.setStyleSheet(f"""
            QLabel {{
                background-color: {default_bg};
                color: white;
                font-weight: bold;
                border-radius: 8px;
                padding: 10px;
            }}
        """)

        top_layout.addWidget(self.currentProductLabel)

        # ---- Side-by-side quantity inputs ----
        qty_row = QWidget()
        qty_layout = QHBoxLayout(qty_row)

        self.qty_input = QLineEdit()
        self.qty_input.setPlaceholderText("Quantity")
        self.bot_input = QLineEdit()
        self.bot_input.setPlaceholderText("Bots")

        qty_layout.addWidget(self.qty_input)
        qty_layout.addWidget(self.bot_input)

        top_layout.addWidget(qty_row)

        # ---- Commit button ----
        commit_btn = QPushButton("Commit Product")
        commit_btn.clicked.connect(self.commitProduct)
        top_layout.addWidget(commit_btn)

        left_layout.addWidget(top_panel)

        # ===========================================================
        #                BOTTOM HALF OF LEFT SIDE
        # ===========================================================
        bottom_panel = QWidget()
        bottom_layout = QVBoxLayout(bottom_panel)

        # --- Scroll area for committed items ---
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        self.commit_container = QWidget()
        self.commit_layout = QVBoxLayout(self.commit_container)
        self.commit_layout.addStretch()

        scroll.setWidget(self.commit_container)
        bottom_layout.addWidget(scroll)

        # --- Deploy button ---
        deploy_btn = QPushButton("DEPLOY")
        deploy_btn.setMinimumHeight(50)
        deploy_btn.clicked.connect(self.deploy)
        bottom_layout.addWidget(deploy_btn)

        left_layout.addWidget(bottom_panel)

        main_splitter.addWidget(left_panel)

        # ===========================================================
        #                       RIGHT SIDE
        # ===========================================================
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)

        product_scroll = QScrollArea()
        product_scroll.setWidgetResizable(True)

        self.button_container = QWidget()
        self.button_layout = QVBoxLayout(self.button_container)
        self.button_layout.addStretch()
        product_scroll.setWidget(self.button_container)

        right_layout.addWidget(product_scroll)

        load_btn = QPushButton("Load Products")
        load_btn.clicked.connect(self.refreshProductList)
        right_layout.addWidget(load_btn)

        main_splitter.addWidget(right_panel)
        main_splitter.setSizes([int(w * 0.4), int(w * 0.6)])

        # ===========================================================
        #                   MAIN WINDOW LAYOUT
        # ===========================================================
        layout = QVBoxLayout()
        layout.addWidget(main_splitter)
        self.setLayout(layout)

    def refreshProductList(self):
        # remove old product buttons
        for i in reversed(range(self.button_layout.count() - 1)):
            item = self.button_layout.itemAt(i)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        
        container_width = self.button_container.width() - 20
        products = loadProducts()
        longest_name = max(products, key=len)
        auto_font = self.fitFontToWidth(longest_name, container_width)

        
        # create new product buttons
        for p in products:
            btn = QPushButton(p)
            
            btn.setFont(auto_font)
            btn.setFixedHeight(50) 
            
            btn.clicked.connect(lambda checked, x=p: self.setCurrentProduct(x))
            self.button_layout.insertWidget(0, btn)
    
    def setCurrentProduct(self, product):
        self.currentProduct = product

        # Always update the label when a product button is pressed
        self.currentProductLabel.setText(product)
        
        auto_font = self.fitFontToWidth(product, self.currentProductLabel.width()-20)
        print(self.currentProductLabel.width()-20,product,auto_font)
        self.currentProductLabel.setFont(auto_font)

    def commitProduct(self):
        if not self.currentProduct:
            print("No product selected.")
            return

        qty = self.qty_input.text().strip()
        bots = self.bot_input.text().strip()

        if not qty.isdigit() or not bots.isdigit():
            print("Quantity and bots must be numbers.")
            return

        entry = (self.currentProduct, int(qty), int(bots))
        self.committedProducts.append(entry)

        self.updateCommittedList()

    def updateCommittedList(self):
        # Clear old widgets
        for i in reversed(range(self.commit_layout.count() - 1)):
            widget = self.commit_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()

        # Add each committed item
        for prod, qty, bots in self.committedProducts:
            label = QLabel(f"{prod} — Qty: {qty}, Bots: {bots}")
            self.commit_layout.insertWidget(0, label)

    def deploy(self):
        print("DEPLOYING:")
        for item in self.committedProducts:
            print(item)

    def fitFontToWidth(self, text, max_width, min_size=6, max_size=72):
        test_font = QFont()
        
        # Start at middle of allowed range
        size = min_size
        test_font.setPointSize(size)
        metrics = QFontMetrics(test_font)
    
        # Grow until too large or hit max_size
        while metrics.horizontalAdvance(text) < max_width and size < max_size:
            size += 1
            test_font.setPointSize(size)
            metrics = QFontMetrics(test_font)
    
        # Enforce minimum
        size = max(size, min_size)
    
        final_font = QFont()
        final_font.setPointSize(size)
        print(size)
        return final_font


    def resizeEvent(self, event):
        # Resize label based on window % (your existing logic)
        new_width = int(self.width() * self.currentProductLabelRatio)
        self.currentProductLabel.setFixedWidth(new_width)
    
        # Always refit font to new width
        if self.currentProduct:
            auto_font = self.fitFontToWidth(self.currentProduct, new_width - 20)
            self.currentProductLabel.setFont(auto_font)
    
        super().resizeEvent(event)

app = QApplication(sys.argv)
window = MainWindow()
window.show()
sys.exit(app.exec())

baseurl = 'https://secretlair.wizards.com'
product = 
driver = webdriver.Chrome()
driver.get(baseurl+product)
qty = driver.find_element(By.CSS_SELECTOR, "select.qty-select")
qty.send_keys("1")
btn = driver.find_element(By.CSS_SELECTOR, ".buy-link-with-qtyselect")
btn.click()
#btn = driver.find_element(By.ID, "minicart-button")
#btn.click()
proceed = driver.find_element(By.CSS_SELECTOR, "button[sf-checkout]")
driver.execute_script("arguments[0].click();", proceed)
btn = driver.find_element(By.CSS_SELECTOR, "button[ng-click='goCart()']")
driver.execute_script("arguments[0].click();", btn)
