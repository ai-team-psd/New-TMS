# ANPR Alert System - Complete Implementation Guide

## Table of Contents
1. [System Overview](#system-overview)
2. [Backend Implementation](#backend-implementation)
3. [Frontend Implementation](#frontend-implementation)
4. [API Documentation](#api-documentation)
5. [Database Schema](#database-schema)
6. [Integration Guide](#integration-guide)
7. [Testing Strategy](#testing-strategy)

## System Overview

The ANPR (Automatic Number Plate Recognition) Alert System is a real-time traffic monitoring solution that:
- Processes vehicle license plate data from cameras
- Generates alerts based on configurable rules
- Provides real-time dashboard monitoring
- Supports acknowledgment workflows
- Maintains audit trails

### Architecture Components
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │    Backend      │    │   Database      │
│   (React/TS)    │◄──►│   (FastAPI)     │◄──►│  (PostgreSQL)   │
│                 │    │                 │    │                 │
│ - Dashboard     │    │ - Alert API     │    │ - ANPRAlert     │
│ - Alert Rules   │    │ - Rules API     │    │ - AlertRule     │
│ - Real-time UI  │    │ - Statistics    │    │ - ANPRData      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Backend Implementation

### 1. Database Models (`backend/app/models/models.py`)

#### ANPRAlert Model
```python
class ANPRAlert(ANPRAlertBase, table=True):
    """
    Core alert model storing all ANPR-generated alerts.
    
    Key Features:
    - Links to ANPRData for plate detection details
    - Supports acknowledgment workflow
    - Tracks alert priority and type
    - Stores location and vehicle metadata
    """
    id: UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    alert_rule_id: UUID = Field(foreign_key="alertrule.id", nullable=False)
    anpr_data_id: UUID = Field(foreign_key="anprdata.id", nullable=False)
    vehicle_id: Optional[UUID] = Field(default=None, foreign_key="vehicle.id")
    
    # Alert Content
    camera_number: int = Field(index=True)  # For fast camera filtering
    plate_number: str = Field(max_length=20, index=True)  # For search
    alert_type: AlertType = Field(index=True)
    alert_priority: AlertPriority = Field(index=True)
    alert_message: str = Field(max_length=500)
    
    # Acknowledgment Workflow
    is_acknowledged: bool = Field(default=False, index=True)
    acknowledged_by: Optional[UUID] = Field(default=None, foreign_key="user.id")
    acknowledged_at: Optional[datetime] = Field(default=None)
    
    # Timestamps and Metadata
    detection_timestamp: datetime = Field(index=True)  # When detected
    location_data: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    vehicle_metadata: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    
    # Relationships
    anpr_data: Optional["ANPRData"] = Relationship(back_populates="alerts")
    alert_rule: Optional["AlertRule"] = Relationship(back_populates="alerts")
    vehicle: Optional["Vehicle"] = Relationship(back_populates="alerts")
    acknowledged_by_user: Optional["User"] = Relationship()
```

#### AlertRule Model
```python
class AlertRule(AlertRuleBase, table=True):
    """
    Configurable rules that trigger alerts when ANPR data matches conditions.
    
    Rule Types:
    - plate_match: Exact plate number matching
    - plate_pattern: Regex pattern matching
    - time_based: Time window restrictions
    - location_based: Geographic area restrictions
    """
    id: UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(max_length=100, unique=True, index=True)
    description: Optional[str] = Field(max_length=500)
    
    # Rule Configuration
    rule_type: AlertType = Field(index=True)
    is_active: bool = Field(default=True, index=True)
    priority: AlertPriority = Field(default=AlertPriority.medium)
    
    # Rule Conditions (JSON configuration)
    conditions: Dict[str, Any] = Field(sa_column=Column(JSON))
    # Example conditions:
    # {
    #   "plate_numbers": ["ABC123", "XYZ789"],
    #   "time_windows": [{"start": "22:00", "end": "06:00"}],
    #   "camera_numbers": [1, 2, 3],
    #   "location_radius": {"lat": 24.7136, "lng": 46.6753, "radius_km": 5}
    # }
    
    # Alert Configuration
    alert_message_template: str = Field(max_length=500)
    notification_settings: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    
    # Relationships
    alerts: List["ANPRAlert"] = Relationship(back_populates="alert_rule")
```

### 2. API Routes (`backend/app/api/routes/alerts.py`)

#### Main Alerts Endpoint
```python
@router.get("/", response_model=ANPRAlertsPublic)
def read_alerts(
    session: SessionDep,
    current_user: CurrentUser,
    skip: int = 0,
    limit: int = 100,
    priority: Optional[AlertPriority] = None,
    is_acknowledged: Optional[bool] = None,
    camera_number: Optional[int] = None,
    hours_back: Optional[int] = 24,
) -> Any:
    """
    Retrieve alerts with comprehensive filtering.
    
    Supports:
    - Pagination (skip/limit)
    - Priority filtering
    - Acknowledgment status filtering
    - Camera-specific filtering
    - Time range filtering
    """
    # Build dynamic query with filters
    query = select(ANPRAlert)
    
    # Time filtering
    if hours_back:
        cutoff_time = datetime.now() - timedelta(hours=hours_back)
        query = query.where(ANPRAlert.created_at >= cutoff_time)
    
    # Apply filters
    if priority:
        query = query.where(ANPRAlert.alert_priority == priority)
    if is_acknowledged is not None:
        query = query.where(ANPRAlert.is_acknowledged == is_acknowledged)
    if camera_number:
        query = query.where(ANPRAlert.camera_number == camera_number)
    
    # Execute with pagination
    alerts = session.exec(
        query.order_by(ANPRAlert.created_at.desc())
        .offset(skip)
        .limit(limit)
    ).all()
    
    # Get total count for pagination
    count_query = select(func.count()).select_from(
        query.subquery()
    )
    total_count = session.exec(count_query).one()
    
    return ANPRAlertsPublic(data=alerts, count=total_count)
```

#### Acknowledgment Workflow
```python
@router.post("/{id}/acknowledge", response_model=ANPRAlertPublic)
def acknowledge_alert(
    session: SessionDep, current_user: CurrentUser, id: UUID
) -> Any:
    """
    Acknowledge an alert (mark as handled).
    
    Updates:
    - is_acknowledged = True
    - acknowledged_by = current_user.id
    - acknowledged_at = now()
    """
    alert = session.get(ANPRAlert, id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    if alert.is_acknowledged:
        raise HTTPException(status_code=400, detail="Alert already acknowledged")
    
    # Update acknowledgment fields
    alert.is_acknowledged = True
    alert.acknowledged_by = current_user.id
    alert.acknowledged_at = datetime.now()
    
    session.add(alert)
    session.commit()
    session.refresh(alert)
    
    return alert
```

#### Statistics Dashboard
```python
@router.get("/statistics/", response_model=dict)
def get_alert_statistics(
    session: SessionDep,
    current_user: CurrentUser,
    hours_back: Optional[int] = 24,
) -> Any:
    """
    Generate dashboard statistics for alert monitoring.
    
    Returns:
    - Total alerts count
    - Unacknowledged alerts count
    - Priority breakdown
    - Camera-wise distribution
    - Recent activity metrics
    """
    cutoff_time = datetime.now() - timedelta(hours=hours_back) if hours_back else None
    
    # Base query with time filter
    base_query = select(ANPRAlert)
    if cutoff_time:
        base_query = base_query.where(ANPRAlert.created_at >= cutoff_time)
    
    # Calculate statistics
    total_alerts = len(session.exec(base_query).all())
    
    unacknowledged_alerts = len(session.exec(
        base_query.where(ANPRAlert.is_acknowledged == False)
    ).all())
    
    # Priority breakdown
    priority_counts = {}
    for priority in AlertPriority:
        count = len(session.exec(
            base_query.where(ANPRAlert.alert_priority == priority)
        ).all())
        priority_counts[priority.value] = count
    
    # Camera distribution (fixed GROUP BY issue)
    camera_query = select(
        ANPRAlert.camera_number, 
        func.count(ANPRAlert.id).label("count")
    )
    if cutoff_time:
        camera_query = camera_query.where(ANPRAlert.created_at >= cutoff_time)
    
    camera_alerts = session.exec(
        camera_query
        .group_by(ANPRAlert.camera_number)
        .order_by(func.count(ANPRAlert.id).desc())
    ).all()
    
    return {
        "total_alerts": total_alerts,
        "unacknowledged_alerts": unacknowledged_alerts,
        "recent_alerts_last_hour": recent_alerts,
        "alerts_by_priority": priority_counts,
        "alerts_by_camera": [
            {"camera_number": camera, "count": count}
            for camera, count in camera_alerts
        ],
        "time_range_hours": hours_back,
        "generated_at": datetime.now().isoformat()
    }
```

### 3. Alert Processing Service (`backend/app/services/alert_processor.py`)

```python
class AlertProcessor:
    """
    Core service for processing ANPR data and generating alerts.
    
    Workflow:
    1. Receive ANPR detection data
    2. Evaluate against active alert rules
    3. Generate alerts for matching conditions
    4. Send notifications (if configured)
    """
    
    def __init__(self, session: Session):
        self.session = session
    
    async def process_anpr_detection(self, anpr_data: ANPRData) -> List[ANPRAlert]:
        """
        Process new ANPR detection and generate alerts.
        """
        generated_alerts = []
        
        # Get all active alert rules
        active_rules = self.session.exec(
            select(AlertRule).where(AlertRule.is_active == True)
        ).all()
        
        for rule in active_rules:
            if await self._evaluate_rule(anpr_data, rule):
                alert = await self._create_alert(anpr_data, rule)
                generated_alerts.append(alert)
        
        return generated_alerts
    
    async def _evaluate_rule(self, anpr_data: ANPRData, rule: AlertRule) -> bool:
        """Evaluate if ANPR data matches alert rule conditions."""
        conditions = rule.conditions
        
        # Plate number matching
        if "plate_numbers" in conditions:
            if anpr_data.plate_number not in conditions["plate_numbers"]:
                return False
        
        # Time window restrictions
        if "time_windows" in conditions:
            current_time = anpr_data.timestamp.time()
            if not self._check_time_windows(current_time, conditions["time_windows"]):
                return False
        
        # Camera restrictions
        if "camera_numbers" in conditions:
            if anpr_data.camera_number not in conditions["camera_numbers"]:
                return False
        
        # Location-based rules
        if "location_radius" in conditions:
            if not self._check_location_radius(anpr_data, conditions["location_radius"]):
                return False
        
        return True
    
    async def _create_alert(self, anpr_data: ANPRData, rule: AlertRule) -> ANPRAlert:
        """Create alert from ANPR data and rule."""
        alert = ANPRAlert(
            alert_rule_id=rule.id,
            anpr_data_id=anpr_data.id,
            camera_number=anpr_data.camera_number,
            plate_number=anpr_data.plate_number,
            alert_type=rule.rule_type,
            alert_priority=rule.priority,
            alert_message=self._format_alert_message(anpr_data, rule),
            detection_timestamp=anpr_data.timestamp,
            location_data={
                "latitude": anpr_data.latitude,
                "longitude": anpr_data.longitude,
                "location_name": anpr_data.location_name
            },
            vehicle_metadata={
                "confidence": anpr_data.confidence,
                "vehicle_type": anpr_data.vehicle_type,
                "direction": anpr_data.direction
            }
        )
        
        self.session.add(alert)
        self.session.commit()
        self.session.refresh(alert)
        
        return alert
```

## Frontend Implementation

### 1. Alert Dashboard Component (`frontend/src/components/Alerts/AlertDashboard.tsx`)

```typescript
/**
 * Main dashboard for monitoring ANPR alerts in real-time.
 * 
 * Features:
 * - Real-time statistics display
 * - Alert filtering and search
 * - Bulk acknowledgment
 * - RTL support for Arabic interface
 */
export const AlertDashboard: React.FC<AlertDashboardProps> = ({
  className,
}) => {
  const { isRTL, getTextAlign, getFlexDirection } = useRTL()

  // State management for filters
  const [selectedPriority, setSelectedPriority] = useState<string>("")
  const [selectedCamera, setSelectedCamera] = useState<string>("")
  const [searchQuery, setSearchQuery] = useState("")
  const [autoRefresh, setAutoRefresh] = useState(true)

  // API hooks for data fetching
  const {
    alerts,
    statistics,
    hasNewAlerts,
    isLoading,
    refetchAlerts,
    refetchStatistics,
  } = useAlertDashboard({
    priority: selectedPriority as AlertPriorityType || undefined,
    camera_number: selectedCamera ? Number.parseInt(selectedCamera) : undefined,
    hours_back: 24,
  })

  // Alert action hooks
  const acknowledgeAlert = useAcknowledgeAlert()
  const bulkAcknowledge = useBulkAcknowledgeAlerts()

  // Priority styling functions
  const getPriorityColor = (priority: string): string => {
    const colors: Record<string, string> = {
      low: "blue",
      medium: "yellow", 
      high: "orange",
      critical: "red",
    }
    return colors[priority] || "gray"
  }

  // Event handlers
  const handleAcknowledgeAlert = useCallback(
    (alertId: string) => {
      acknowledgeAlert.mutate(alertId)
    },
    [acknowledgeAlert],
  )

  const handleBulkAcknowledge = useCallback(() => {
    const unacknowledgedIds = alerts
      .filter((alert) => !alert.is_acknowledged)
      .map((alert) => alert.id)

    if (unacknowledgedIds.length > 0) {
      bulkAcknowledge.mutate(unacknowledgedIds)
    }
  }, [alerts, bulkAcknowledge])

  // Filter alerts based on search and filters
  const filteredAlerts = alerts.filter((alert) => {
    if (selectedPriority && alert.alert_priority !== selectedPriority)
      return false
    if (selectedCamera && alert.camera_number.toString() !== selectedCamera)
      return false
    if (
      searchQuery &&
      !alert.plate_number.toLowerCase().includes(searchQuery.toLowerCase())
    )
      return false
    return true
  })

  return (
    <Box className={className} dir={isRTL ? "rtl" : "ltr"}>
      {/* Statistics Cards - Real-time metrics */}
      <Grid templateColumns={{ base: "1fr", md: "repeat(2, 1fr)", lg: "repeat(4, 1fr)" }} gap={4} mb={6}>
        {/* Total Alerts Card */}
        <Card.Root>
          <Card.Body>
            <Stat.Root>
              <Flex justify="space-between" align="center">
                <Box>
                  <Stat.Label fontSize="sm" color="gray.500">
                    إجمالي التنبيهات
                  </Stat.Label>
                  <Stat.ValueText fontSize="2xl" fontWeight="bold">
                    {(statistics as any)?.total_alerts || 0}
                  </Stat.ValueText>
                </Box>
                <Box p={3} borderRadius="lg" bg="blue.100" color="blue.600">
                  <Bell size={24} />
                </Box>
              </Flex>
            </Stat.Root>
          </Card.Body>
        </Card.Root>

        {/* Additional stat cards... */}
      </Grid>

      {/* Filters Section */}
      <Card.Root mb={4}>
        <Card.Body>
          <Flex direction={getFlexDirection("row")} gap={4} align="center" wrap="wrap">
            {/* Search Input */}
            <Input
              placeholder="البحث برقم اللوحة..."
              maxW="200px"
              size="sm"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />

            {/* Priority Filter */}
            <Box minW="150px">
              <NativeSelect.Root>
                <NativeSelect.Field
                  placeholder="الأولوية"
                  value={selectedPriority}
                  onChange={(e: React.ChangeEvent<HTMLSelectElement>) =>
                    setSelectedPriority(e.target.value)
                  }
                >
                  <option value="">جميع الأولويات</option>
                  <option value="critical">حرج</option>
                  <option value="high">عالي</option>
                  <option value="medium">متوسط</option>
                  <option value="low">منخفض</option>
                </NativeSelect.Field>
              </NativeSelect.Root>
            </Box>

            {/* Camera Filter with safe undefined handling */}
            <Box minW="150px">
              <NativeSelect.Root>
                <NativeSelect.Field
                  placeholder="الكاميرا"
                  value={selectedCamera}
                  onChange={(e: React.ChangeEvent<HTMLSelectElement>) =>
                    setSelectedCamera(e.target.value)
                  }
                >
                  <option value="">جميع الكاميرات</option>
                  {statistics && (statistics as any).alerts_by_camera
                    ?.filter((camera: any) => 
                      camera?.camera_number != null && 
                      camera?.camera_number !== undefined
                    )
                    ?.map((camera: any) => (
                      <option
                        key={camera.camera_number}
                        value={camera.camera_number.toString()}
                      >
                        كاميرا {camera.camera_number}
                      </option>
                    ))}
                </NativeSelect.Field>
              </NativeSelect.Root>
            </Box>
          </Flex>
        </Card.Body>
      </Card.Root>

      {/* Alerts List with acknowledgment actions */}
      <Card.Root>
        <Card.Body p={0}>
          <VStack gap={0} maxH="600px" overflowY="auto">
            {filteredAlerts.map((alert, index) => (
              <Box key={alert.id} w="full">
                <Box p={4} bg={alert.is_acknowledged ? "gray.50" : "white"}>
                  <Flex direction={getFlexDirection("row")} justify="space-between" align="start">
                    <VStack align={isRTL ? "end" : "start"} gap={2} flex={1}>
                      {/* Alert priority badge */}
                      <HStack>
                        <Badge
                          colorScheme={getPriorityColor(alert.alert_priority)}
                          variant="solid"
                        >
                          {getPriorityText(alert.alert_priority)}
                        </Badge>
                        <Text fontSize="sm" color="gray.500">
                          كاميرا {alert.camera_number}
                        </Text>
                      </HStack>

                      {/* Alert message and plate number */}
                      <Text fontWeight="medium">{alert.alert_message}</Text>
                      <Text fontSize="sm">
                        رقم اللوحة: <Text as="span" fontWeight="bold">{alert.plate_number}</Text>
                      </Text>
                    </VStack>

                    {/* Action buttons */}
                    <VStack gap={1}>
                      {!alert.is_acknowledged && (
                        <IconButton
                          aria-label="تأكيد التنبيه"
                          size="sm"
                          colorScheme="green"
                          variant="outline"
                          onClick={() => handleAcknowledgeAlert(alert.id)}
                        >
                          <Check size={16} />
                        </IconButton>
                      )}
                    </VStack>
                  </Flex>
                </Box>
              </Box>
            ))}
          </VStack>
        </Card.Body>
      </Card.Root>
    </Box>
  )
}
```

### 2. Custom Hooks (`frontend/src/hooks/useAlerts.ts`)

```typescript
/**
 * Custom hook for alert dashboard data management.
 * 
 * Provides:
 * - Real-time alert fetching
 * - Statistics calculation
 * - Automatic refresh functionality
 * - Error handling
 */
export const useAlertDashboard = (filters: AlertDashboardFilters) => {
  const [alerts, setAlerts] = useState<ANPRAlertPublic[]>([])
  const [statistics, setStatistics] = useState<AlertStatistics | null>(null)
  const [hasNewAlerts, setHasNewAlerts] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Fetch alerts with filters
  const fetchAlerts = useCallback(async () => {
    setIsLoading(true)
    setError(null)
    
    try {
      const params = new URLSearchParams()
      if (filters.priority) params.append('priority', filters.priority)
      if (filters.camera_number) params.append('camera_number', filters.camera_number.toString())
      if (filters.hours_back) params.append('hours_back', filters.hours_back.toString())
      
      const response = await AlertsService.readAlerts({
        query: {
          ...filters,
          limit: 100
        }
      })
      
      setAlerts(response.data)
      
      // Check for new alerts (simple comparison by count)
      const newCount = response.data.filter(alert => !alert.is_acknowledged).length
      setHasNewAlerts(newCount > 0)
      
    } catch (err) {
      console.error('Failed to fetch alerts:', err)
      setError('فشل في تحميل التنبيهات')
    } finally {
      setIsLoading(false)
    }
  }, [filters])

  // Fetch statistics
  const fetchStatistics = useCallback(async () => {
    try {
      const stats = await AlertsService.getAlertStatistics({
        query: { hours_back: filters.hours_back || 24 }
      })
      setStatistics(stats)
    } catch (err) {
      console.error('Failed to fetch statistics:', err)
    }
  }, [filters.hours_back])

  // Auto-refresh functionality
  useEffect(() => {
    fetchAlerts()
    fetchStatistics()
    
    // Set up auto-refresh every 30 seconds
    const interval = setInterval(() => {
      fetchAlerts()
      fetchStatistics()
    }, 30000)
    
    return () => clearInterval(interval)
  }, [fetchAlerts, fetchStatistics])

  return {
    alerts,
    statistics,
    hasNewAlerts,
    isLoading,
    error,
    refetchAlerts: fetchAlerts,
    refetchStatistics: fetchStatistics
  }
}

/**
 * Hook for acknowledging individual alerts.
 */
export const useAcknowledgeAlert = () => {
  return useMutation({
    mutationFn: async (alertId: string) => {
      return await AlertsService.acknowledgeAlert({
        path: { id: alertId }
      })
    },
    onSuccess: () => {
      // Invalidate queries to refresh data
      queryClient.invalidateQueries(['alerts'])
      queryClient.invalidateQueries(['alert-statistics'])
    },
    onError: (error) => {
      console.error('Failed to acknowledge alert:', error)
    }
  })
}

/**
 * Hook for bulk acknowledging multiple alerts.
 */
export const useBulkAcknowledgeAlerts = () => {
  return useMutation({
    mutationFn: async (alertIds: string[]) => {
      return await AlertsService.bulkAcknowledgeAlerts({
        body: { alert_ids: alertIds }
      })
    },
    onSuccess: () => {
      queryClient.invalidateQueries(['alerts'])
      queryClient.invalidateQueries(['alert-statistics'])
    }
  })
}
```

### 3. Alert Rules Management (`frontend/src/components/Alerts/AlertRulesManager.tsx`)

```typescript
/**
 * Component for managing alert rules configuration.
 * 
 * Features:
 * - Create/edit/delete alert rules
 * - Rule conditions configuration
 * - Priority and notification settings
 * - Rule activation/deactivation
 */
export const AlertRulesManager: React.FC = () => {
  const [rules, setRules] = useState<AlertRulePublic[]>([])
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false)
  const [editingRule, setEditingRule] = useState<AlertRulePublic | null>(null)

  // Fetch alert rules
  const { data: rulesData, isLoading } = useQuery({
    queryKey: ['alert-rules'],
    queryFn: () => AlertRulesService.readAlertRules()
  })

  // Rule form validation schema
  const ruleSchema = z.object({
    name: z.string().min(1, 'اسم القاعدة مطلوب'),
    description: z.string().optional(),
    rule_type: z.enum(['plate_match', 'time_based', 'location_based']),
    priority: z.enum(['low', 'medium', 'high', 'critical']),
    is_active: z.boolean(),
    conditions: z.object({
      plate_numbers: z.array(z.string()).optional(),
      time_windows: z.array(z.object({
        start: z.string(),
        end: z.string()
      })).optional(),
      camera_numbers: z.array(z.number()).optional()
    }),
    alert_message_template: z.string().min(1, 'رسالة التنبيه مطلوبة')
  })

  const CreateRuleForm = () => {
    const form = useForm<z.infer<typeof ruleSchema>>({
      resolver: zodResolver(ruleSchema),
      defaultValues: {
        is_active: true,
        priority: 'medium',
        rule_type: 'plate_match',
        conditions: {}
      }
    })

    const onSubmit = async (data: z.infer<typeof ruleSchema>) => {
      try {
        await AlertRulesService.createAlertRule({ body: data })
        setIsCreateModalOpen(false)
        // Refresh rules list
        queryClient.invalidateQueries(['alert-rules'])
      } catch (error) {
        console.error('Failed to create rule:', error)
      }
    }

    return (
      <Box as="form" onSubmit={form.handleSubmit(onSubmit)}>
        {/* Rule Name */}
        <FormControl isInvalid={!!form.formState.errors.name}>
          <FormLabel>اسم القاعدة</FormLabel>
          <Input {...form.register('name')} placeholder="أدخل اسم القاعدة" />
          <FormErrorMessage>{form.formState.errors.name?.message}</FormErrorMessage>
        </FormControl>

        {/* Rule Type */}
        <FormControl>
          <FormLabel>نوع القاعدة</FormLabel>
          <NativeSelect.Root>
            <NativeSelect.Field {...form.register('rule_type')}>
              <option value="plate_match">مطابقة رقم اللوحة</option>
              <option value="time_based">قيود زمنية</option>
              <option value="location_based">قيود مكانية</option>
            </NativeSelect.Field>
          </NativeSelect.Root>
        </FormControl>

        {/* Priority */}
        <FormControl>
          <FormLabel>الأولوية</FormLabel>
          <NativeSelect.Root>
            <NativeSelect.Field {...form.register('priority')}>
              <option value="low">منخفض</option>
              <option value="medium">متوسط</option>
              <option value="high">عالي</option>
              <option value="critical">حرج</option>
            </NativeSelect.Field>
          </NativeSelect.Root>
        </FormControl>

        {/* Plate Numbers (for plate_match type) */}
        {form.watch('rule_type') === 'plate_match' && (
          <FormControl>
            <FormLabel>أرقام اللوحات</FormLabel>
            <Textarea 
              placeholder="أدخل أرقام اللوحات (واحد في كل سطر)"
              {...form.register('conditions.plate_numbers')}
            />
          </FormControl>
        )}

        {/* Alert Message Template */}
        <FormControl isInvalid={!!form.formState.errors.alert_message_template}>
          <FormLabel>رسالة التنبيه</FormLabel>
          <Textarea 
            {...form.register('alert_message_template')}
            placeholder="تم رصد اللوحة {plate_number} في الكاميرا {camera_number}"
          />
        </FormControl>

        {/* Submit Button */}
        <Button type="submit" colorScheme="blue" isLoading={form.formState.isSubmitting}>
          إنشاء القاعدة
        </Button>
      </Box>
    )
  }

  return (
    <Box>
      {/* Header with Create Button */}
      <Flex justify="space-between" align="center" mb={6}>
        <Text fontSize="2xl" fontWeight="bold">قواعد التنبيهات</Text>
        <Button colorScheme="blue" onClick={() => setIsCreateModalOpen(true)}>
          إضافة قاعدة جديدة
        </Button>
      </Flex>

      {/* Rules List */}
      <Grid templateColumns="repeat(auto-fill, minmax(300px, 1fr))" gap={4}>
        {rulesData?.data?.map((rule) => (
          <Card.Root key={rule.id}>
            <Card.Header>
              <Flex justify="space-between" align="center">
                <Text fontWeight="bold">{rule.name}</Text>
                <Badge colorScheme={rule.is_active ? 'green' : 'gray'}>
                  {rule.is_active ? 'نشط' : 'غير نشط'}
                </Badge>
              </Flex>
            </Card.Header>
            <Card.Body>
              <VStack align="start" gap={2}>
                <Text fontSize="sm" color="gray.600">{rule.description}</Text>
                <HStack>
                  <Badge colorScheme={getPriorityColor(rule.priority)}>
                    {getPriorityText(rule.priority)}
                  </Badge>
                  <Text fontSize="sm">{getRuleTypeText(rule.rule_type)}</Text>
                </HStack>
              </VStack>
            </Card.Body>
            <Card.Footer>
              <HStack>
                <IconButton
                  aria-label="تعديل القاعدة"
                  size="sm"
                  variant="outline"
                  onClick={() => setEditingRule(rule)}
                >
                  <Edit size={16} />
                </IconButton>
                <IconButton
                  aria-label={rule.is_active ? 'إيقاف القاعدة' : 'تفعيل القاعدة'}
                  size="sm"
                  variant="outline"
                  colorScheme={rule.is_active ? 'red' : 'green'}
                >
                  {rule.is_active ? <Pause size={16} /> : <Play size={16} />}
                </IconButton>
              </HStack>
            </Card.Footer>
          </Card.Root>
        ))}
      </Grid>

      {/* Create Rule Modal */}
      <Modal isOpen={isCreateModalOpen} onClose={() => setIsCreateModalOpen(false)}>
        <Modal.Content>
          <Modal.Header>إنشاء قاعدة تنبيه جديدة</Modal.Header>
          <Modal.Body>
            <CreateRuleForm />
          </Modal.Body>
        </Modal.Content>
      </Modal>
    </Box>
  )
}
```

## API Documentation

### Alert Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/alerts/` | List alerts with filtering |
| `GET` | `/api/v1/alerts/{id}` | Get specific alert |
| `POST` | `/api/v1/alerts/{id}/acknowledge` | Acknowledge alert |
| `POST` | `/api/v1/alerts/bulk-acknowledge` | Bulk acknowledge alerts |
| `GET` | `/api/v1/alerts/statistics/` | Get dashboard statistics |
| `GET` | `/api/v1/alerts/live/poll` | Long polling for real-time updates |

### Alert Rules Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/alert-rules/` | List alert rules |
| `POST` | `/api/v1/alert-rules/` | Create alert rule |
| `GET` | `/api/v1/alert-rules/{id}` | Get specific rule |
| `PUT` | `/api/v1/alert-rules/{id}` | Update alert rule |
| `DELETE` | `/api/v1/alert-rules/{id}` | Delete alert rule |

## Database Schema

### Tables Overview
```sql
-- ANPRAlert table
CREATE TABLE anpralert (
    id UUID PRIMARY KEY,
    alert_rule_id UUID REFERENCES alertrule(id),
    anpr_data_id UUID REFERENCES anprdata(id),
    vehicle_id UUID REFERENCES vehicle(id),
    camera_number INTEGER NOT NULL,
    plate_number VARCHAR(20) NOT NULL,
    alert_type VARCHAR(50) NOT NULL,
    alert_priority VARCHAR(20) NOT NULL,
    alert_message VARCHAR(500) NOT NULL,
    is_acknowledged BOOLEAN DEFAULT FALSE,
    acknowledged_by UUID REFERENCES user(id),
    acknowledged_at TIMESTAMP,
    detection_timestamp TIMESTAMP NOT NULL,
    location_data JSONB,
    vehicle_metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Performance indexes
CREATE INDEX idx_anpralert_camera_number ON anpralert(camera_number);
CREATE INDEX idx_anpralert_plate_number ON anpralert(plate_number);
CREATE INDEX idx_anpralert_priority ON anpralert(alert_priority);
CREATE INDEX idx_anpralert_acknowledged ON anpralert(is_acknowledged);
CREATE INDEX idx_anpralert_detection_time ON anpralert(detection_timestamp);
CREATE INDEX idx_anpralert_created_at ON anpralert(created_at);

-- AlertRule table
CREATE TABLE alertrule (
    id UUID PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    description VARCHAR(500),
    rule_type VARCHAR(50) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    priority VARCHAR(20) DEFAULT 'medium',
    conditions JSONB NOT NULL,
    alert_message_template VARCHAR(500) NOT NULL,
    notification_settings JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Indexes for alert rules
CREATE INDEX idx_alertrule_active ON alertrule(is_active);
CREATE INDEX idx_alertrule_type ON alertrule(rule_type);
```

## Integration Guide

### 1. Adding New Alert Types

1. **Update Enum in Models**:
```python
class AlertType(str, Enum):
    plate_match = "plate_match"
    time_violation = "time_violation"
    location_violation = "location_violation"
    speed_violation = "speed_violation"  # New type
```

2. **Update Alert Processor**:
```python
async def _evaluate_rule(self, anpr_data: ANPRData, rule: AlertRule) -> bool:
    # Add new rule evaluation logic
    if rule.rule_type == AlertType.speed_violation:
        return self._check_speed_violation(anpr_data, rule.conditions)
    # ... existing logic
```

3. **Update Frontend Components**:
```typescript
// Add new option in rule creation form
<option value="speed_violation">مخالفة السرعة</option>
```

### 2. Real-time Notifications

```python
# In alert processor
async def _create_alert(self, anpr_data: ANPRData, rule: AlertRule) -> ANPRAlert:
    alert = ANPRAlert(...)
    
    # Send real-time notification
    await self._send_notification(alert, rule)
    
    return alert

async def _send_notification(self, alert: ANPRAlert, rule: AlertRule):
    if rule.notification_settings:
        # WebSocket notification
        await websocket_manager.broadcast({
            "type": "new_alert",
            "alert": alert.dict(),
            "priority": alert.alert_priority
        })
        
        # Email notification (if configured)
        if rule.notification_settings.get("email_enabled"):
            await email_service.send_alert_email(alert)
```

## Testing Strategy

### Backend Tests
```python
# Test alert creation
async def test_create_alert_from_anpr_data(session: Session):
    # Create test rule
    rule = AlertRule(
        name="Test Rule",
        rule_type=AlertType.plate_match,
        conditions={"plate_numbers": ["ABC123"]},
        alert_message_template="Test alert for {plate_number}"
    )
    session.add(rule)
    
    # Create test ANPR data
    anpr_data = ANPRData(
        plate_number="ABC123",
        camera_number=1,
        timestamp=datetime.now()
    )
    session.add(anpr_data)
    session.commit()
    
    # Process alert
    processor = AlertProcessor(session)
    alerts = await processor.process_anpr_detection(anpr_data)
    
    assert len(alerts) == 1
    assert alerts[0].plate_number == "ABC123"
    assert alerts[0].alert_rule_id == rule.id

# Test API endpoints
async def test_get_alerts_with_filters(client: AsyncClient):
    response = await client.get(
        "/api/v1/alerts/?priority=high&camera_number=1"
    )
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "count" in data
```

### Frontend Tests
```typescript
// Test alert dashboard component
test('should display alerts correctly', async ({ page }) => {
  await page.goto('/alerts')
  
  // Check if statistics are displayed
  await expect(page.getByText('إجمالي التنبيهات')).toBeVisible()
  
  // Test filtering
  await page.selectOption('[data-testid="priority-filter"]', 'high')
  await expect(page.getByText('عالي')).toBeVisible()
  
  // Test acknowledgment
  await page.click('[data-testid="acknowledge-button"]')
  await expect(page.getByText('مؤكد')).toBeVisible()
})

// Test real-time updates
test('should receive real-time alert updates', async ({ page }) => {
  await page.goto('/alerts')
  
  // Mock WebSocket connection
  await page.evaluate(() => {
    window.mockWebSocket.send(JSON.stringify({
      type: 'new_alert',
      alert: { id: '123', priority: 'critical' }
    }))
  })
  
  // Check if new alert appears
  await expect(page.getByTestId('alert-123')).toBeVisible()
})
```

This comprehensive guide covers the complete ANPR Alert System implementation with detailed code explanations for both backend and frontend components. The system provides real-time monitoring, configurable alerting, and a full Arabic RTL interface for traffic management operations. 