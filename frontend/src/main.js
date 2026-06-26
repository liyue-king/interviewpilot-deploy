import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import './style.css'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import App from './App.vue'
import router from './router'
import agconnect from "@hw-agconnect/api";
import "@hw-agconnect/auth";
import "@hw-agconnect/instance";

const app = createApp(App)
const pinia = createPinia()

var agConnectConfig = {
    // 从AGC控制台获取的配置信息
    client_id: "1978972800911682240",
    client_secret: "4195B548F023C8593B521F03DBDFC4FCBDAB5B99082D84A64D31921BC191B704",
    api_key: "DgEDABse1XQ1y8mNtTofOedFsdhlU1YIrkerdLpuk7mxH0FdQXtsIyMEy1anUaG/PCLDGPDC8RIgH69YUKBKEaA0Ua4BFSQJqmrGDw=="// ... 其他配置项
};
agconnect.instance().configInstance(agConnectConfig);


app.use(pinia)
app.use(router)
app.use(ElementPlus, { locale: zhCn })

// Register all Element Plus icons
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

app.mount('#app')
