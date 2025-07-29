# نظام إدارة الحوادث المرورية المحسن - Enhanced Accidents Management System

## نظرة عامة | Overview

تم تطوير نظام إدارة الحوادث المرورية ليوفر واجهة شاملة ومتقدمة لإدارة الحوادث المرورية مع دعم الأدوار المختلفة للمستخدمين ودعم اللغة العربية (RTL).

This enhanced accidents management system provides a comprehensive interface for managing traffic accidents with role-based access control and RTL (Arabic) language support.

## الميزات الجديدة | New Features

### 🔐 نظام الأدوار والصلاحيات | Role-Based Access Control
- **دور إدارة الحوادث (Accident Role)**: صلاحية كاملة لإدارة الحوادث
- **دور المدير (Admin Role)**: صلاحية كاملة على جميع الأنظمة
- **دور المستخدم العادي (User Role)**: عرض محدود للمعلومات
- **التحقق التلقائي من الصلاحيات**: منع الوصول غير المصرح به

### 📊 لوحة تحكم تفاعلية | Interactive Dashboard
- **إحصائيات مرئية**: عرض إجمالي الحوادث والحالات المختلفة
- **أشرطة التقدم**: توزيع حالات الحوادث
- **المدن الأكثر حوادث**: ترتيب المدن حسب عدد الحوادث
- **تحليلات متقدمة**: إحصائيات المركبات والإصابات والوفيات

### 🗺️ خريطة تفاعلية محسنة | Enhanced Interactive Map
- **عرض الحوادث على الخريطة**: مع إمكانية النقر للتفاصيل
- **اختيار المواقع**: تحديد مواقع جديدة للحوادث
- **معلومات الموقع**: عرض الإحداثيات والإحصائيات

### 📝 إدارة شاملة للحوادث | Comprehensive Accident Management
- **قائمة مفصلة**: جدول شامل بجميع معلومات الحوادث
- **بحث وفلترة متقدمة**: بحث بالمدينة، الطريق، رقم الحادث
- **تفاصيل الحادث**: عرض شامل لجميع معلومات الحادث
- **إجراءات سريعة**: تعديل وحذف الحوادث

### 🌐 دعم اللغة العربية (RTL) | Arabic (RTL) Language Support
- **واجهة باللغة العربية**: جميع النصوص والتسميات
- **تخطيط RTL**: اتجاه النص من اليمين إلى اليسار
- **تنسيق التواريخ**: عرض التواريخ بالتقويم الهجري والميلادي

## الملفات الجديدة | New Files

### 🔧 Hooks & Utilities
```
src/hooks/useRolePermissions.ts  # إدارة صلاحيات المستخدمين
```

### 🎨 Components
```
src/components/Accidents/
├── AccidentsDashboard.tsx       # لوحة التحكم الرئيسية
├── AccidentsList.tsx           # قائمة الحوادث
├── AccidentDetails.tsx         # تفاصيل الحادث
├── AccidentMap.tsx             # خريطة الحوادث
├── AccidentStats.tsx           # إحصائيات الحوادث
├── AccidentRoleBasedNav.tsx    # التنقل حسب الدور
└── AccidentManagementPage.tsx  # الصفحة الشاملة
```

## الاستخدام | Usage

### 1. الوصول للنظام | System Access
```typescript
// التحقق من صلاحيات المستخدم
const permissions = useRolePermissions()

if (permissions.canViewAccidents) {
  // عرض واجهة إدارة الحوادث
}
```

### 2. عرض لوحة التحكم | Dashboard Display
```typescript
import AccidentManagementPage from '@/components/Accidents/AccidentManagementPage'

// عرض الصفحة الشاملة
<AccidentManagementPage initialView="list" />
```

### 3. أنواع العرض | View Types
- **`list`**: قائمة الحوادث (الافتراضي)
- **`map`**: خريطة الحوادث
- **`analytics`**: التحليلات والإحصائيات

## الصلاحيات | Permissions

### مستويات الوصول | Access Levels

| الدور | عرض الحوادث | إضافة حادث | تعديل الحادث | حذف الحادث | إدارة كاملة |
|-------|-------------|-----------|-------------|-----------|------------|
| **accident** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **admin** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **superuser** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **user** | ❌ | ❌ | ❌ | ❌ | ❌ |

## المميزات التقنية | Technical Features

### 🎯 تحسينات الأداء | Performance Optimizations
- **React Query**: إدارة حالة البيانات
- **Lazy Loading**: تحميل المكونات عند الحاجة
- **Memoization**: تحسين الذاكرة للحسابات

### 📱 التصميم المتجاوب | Responsive Design
- **Mobile First**: تصميم محمول أولاً
- **Tablet Support**: دعم الأجهزة اللوحية
- **Desktop Layout**: تخطيط مكتبي متقدم

### 🔒 الأمان | Security
- **Role Validation**: التحقق من الأدوار في الواجهة
- **Backend Authorization**: تأمين API الخلفي
- **Permission Checks**: فحص الصلاحيات قبل كل إجراء

## التطوير المستقبلي | Future Development

### 📈 ميزات مخططة | Planned Features
- **تصدير التقارير**: PDF و Excel
- **إشعارات في الوقت الفعلي**: WebSocket
- **تحليلات متقدمة**: AI/ML للتنبؤ
- **تكامل GPS**: تتبع المركبات

### 🔧 تحسينات تقنية | Technical Improvements
- **PWA Support**: تطبيق ويب تقدمي
- **Offline Mode**: العمل بدون إنترنت
- **Performance Monitoring**: مراقبة الأداء

## المتطلبات | Requirements

### Frontend Dependencies
```json
{
  "@chakra-ui/react": "^3.x",
  "@tanstack/react-query": "^5.x",
  "@tanstack/react-router": "^1.x",
  "react-leaflet": "^4.x",
  "react-hook-form": "^7.x"
}
```

### Backend Requirements
- **FastAPI**: Python web framework
- **SQLModel**: Database ORM
- **PostgreSQL**: Primary database
- **JWT Authentication**: User authentication

## التثبيت والإعداد | Installation & Setup

### 1. نسخ المشروع | Clone Project
```bash
git clone <repository-url>
cd New-TMS
```

### 2. إعداد Frontend
```bash
cd frontend
npm install
npm run dev
```

### 3. إعداد Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 4. إعداد قاعدة البيانات | Database Setup
```bash
alembic upgrade head
```

## الدعم والمساعدة | Support & Help

### 📚 الوثائق | Documentation
- [API Documentation](../backend/docs/)
- [Frontend Components](./frontend/docs/)
- [User Guide](./docs/user-guide.md)

### 🐛 الإبلاغ عن المشاكل | Bug Reports
- إنشاء issue في GitHub
- تضمين خطوات إعادة إنتاج المشكلة
- إرفاق لقطات الشاشة إن أمكن

---

## ملاحظات التطوير | Development Notes

تم تطوير هذا النظام مع مراعاة أفضل الممارسات في:
- **Clean Code**: كود نظيف وقابل للقراءة
- **Type Safety**: TypeScript للأمان النوعي
- **Accessibility**: إمكانية الوصول للجميع
- **Internationalization**: دعم متعدد اللغات

This system was developed following best practices in clean code, type safety, accessibility, and internationalization.
