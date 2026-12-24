package com.aixion.controltower

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import com.aixion.controltower.core.ui.components.ColorfulWaveBackdrop
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Badge
import androidx.compose.material3.BadgedBox
import androidx.compose.material3.Icon
import androidx.compose.material3.LocalRippleConfiguration
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.RippleConfiguration
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.path
import androidx.compose.ui.unit.dp
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.NavType
import androidx.navigation.navArgument
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AccountCircle
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Notifications
import com.aixion.controltower.core.ui.ForegroundRefreshEffect
import com.aixion.controltower.core.ui.theme.ControlTowerTheme
import com.aixion.controltower.core.ui.theme.LocalTowerPalette
import com.aixion.controltower.feature.agentruns.AgentRunsScreen
import com.aixion.controltower.feature.agenttasks.AgentTasksScreen
import com.aixion.controltower.feature.agentaccess.AgentAccessScreen
import com.aixion.controltower.feature.approvals.ApprovalDetailScreen
import com.aixion.controltower.feature.approvals.ApprovalInboxScreen
import com.aixion.controltower.feature.approvals.ApprovalInboxSection
import com.aixion.controltower.feature.approvals.ApprovalsUiState
import com.aixion.controltower.feature.approvals.ApprovalsViewModel
import com.aixion.controltower.feature.approvals.filterApprovalsForInbox
import com.aixion.controltower.feature.audit.AuditTrailScreen
import com.aixion.controltower.feature.auth.AuthScreen
import com.aixion.controltower.feature.auth.AuthViewModel
import com.aixion.controltower.feature.auth.LogoutConfirmationDialog
import com.aixion.controltower.feature.command.CommandChatScreen
import com.aixion.controltower.feature.connectors.ConnectorsScreen
import com.aixion.controltower.feature.diff.DiffViewerScreen
import com.aixion.controltower.feature.home.HomeScreen
import com.aixion.controltower.feature.mcp.MCPQueueScreen
import com.aixion.controltower.feature.mcp.MCPQueueViewModel
import com.aixion.controltower.feature.ops.RuntimeReadinessScreen
import com.aixion.controltower.feature.projects.ProjectsScreen
import com.aixion.controltower.feature.tests.TestRunsScreen
import com.aixion.controltower.feature.workorders.WorkOrdersScreen
import com.aixion.controltower.navigation.AuthSessionGate
import com.aixion.controltower.navigation.Route
import com.aixion.controltower.navigation.primaryRouteFor
import com.aixion.controltower.navigation.primaryRoutes
import com.aixion.controltower.navigation.routeTitleFor
import com.aixion.controltower.navigation.shouldPopBackToInbox
import com.aixion.controltower.notifications.NotificationDeepLink
import com.aixion.controltower.notifications.PushDeviceRegistrationRepository
import com.aixion.controltower.notifications.PushRegistrationResult

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ControlTowerApp(
    notificationDeepLink: NotificationDeepLink? = null,
    notificationEventId: Long = 0L,
    onNotificationConsumed: (Long) -> Unit = {}
) {
    ControlTowerTheme {
        val palette = LocalTowerPalette.current
        val navController = rememberNavController()
        val authViewModel: AuthViewModel = viewModel()
        val authState by authViewModel.state.collectAsState()
        val approvalsViewModel: ApprovalsViewModel = viewModel()
        val approvalsState by approvalsViewModel.state.collectAsState()
        val mcpQueueViewModel: MCPQueueViewModel = viewModel()
        var showLogoutConfirmation by remember { mutableStateOf(false) }
        val backStackEntry = navController.currentBackStackEntryAsState().value
        val currentRoute = backStackEntry?.destination?.route ?: Route.Auth.value
        val showMainShell = AuthSessionGate.shouldShowMainShell(
            authenticated = authState.authenticated,
            sessionChecked = authState.sessionChecked,
            currentRoute = currentRoute
        )

        fun requestLogoutConfirmation() {
            showLogoutConfirmation = true
        }

        fun confirmLogout() {
            showLogoutConfirmation = false
            authViewModel.logout()
            navController.navigate(Route.Auth.value) {
                launchSingleTop = true
                popUpTo(0) { inclusive = true }
            }
        }

        BackHandler(
            enabled = shouldShowLogoutConfirmationOnBack(
                authenticated = authState.authenticated,
                sessionChecked = authState.sessionChecked,
                currentRoute = currentRoute,
                dialogVisible = showLogoutConfirmation
            )
        ) {
            requestLogoutConfirmation()
        }

        LogoutConfirmationDialog(
            visible = showLogoutConfirmation,
            onConfirm = ::confirmLogout,
            onDismiss = { showLogoutConfirmation = false }
        )

        LaunchedEffect(currentRoute, authState.authenticated, authState.sessionChecked) {
            AuthSessionGate.redirectRoute(
                currentRoute = currentRoute,
                authenticated = authState.authenticated,
                sessionChecked = authState.sessionChecked
            )?.let { target ->
                navController.navigate(target) {
                    launchSingleTop = true
                    if (target == Route.Auth.value) {
                        popUpTo(currentRoute) { inclusive = true }
                    } else {
                        popUpTo(Route.Auth.value) { inclusive = true }
                    }
                }
            }
        }

        val context = LocalContext.current
        LaunchedEffect(authState.authenticated, authState.sessionChecked) {
            if (authState.sessionChecked && authState.authenticated) {
                approvalsViewModel.refresh()
            }
        }
        if (authState.sessionChecked && authState.authenticated) {
            val pushRepository = remember(context.applicationContext) {
                PushDeviceRegistrationRepository(context.applicationContext)
            }
            ForegroundRefreshEffect(
                intervalMillis = 15L * 60L * 1_000L,
                onRefresh = {
                    when (pushRepository.refreshRegistrationIfNeeded()) {
                        PushRegistrationResult.REGISTERED,
                        PushRegistrationResult.REGISTERED_CLEANUP_PENDING,
                        PushRegistrationResult.PERMISSION_REQUIRED,
                        PushRegistrationResult.PERMISSION_REQUIRED_CLEANUP_PENDING,
                        PushRegistrationResult.FIREBASE_NOT_CONFIGURED -> true
                        PushRegistrationResult.BACKEND_UNAVAILABLE -> false
                    }
                }
            )
        }

        LaunchedEffect(notificationDeepLink, notificationEventId, authState.authenticated, authState.sessionChecked) {
            if (!AuthSessionGate.canOpenProtectedRoute(authState.authenticated, authState.sessionChecked)) {
                return@LaunchedEffect
            }
            when (releaseOneNotificationDestination(notificationDeepLink)) {
                Route.ApprovalDetail -> {
                    val approvalLink = notificationDeepLink as? NotificationDeepLink.ApprovalRequest
                        ?: return@LaunchedEffect
                    approvalsViewModel.openApprovalById(approvalLink.entityId)
                    navController.navigate(Route.ApprovalDetail.value) { launchSingleTop = true }
                }
                else -> Unit
            }
            if (notificationDeepLink != null) {
                onNotificationConsumed(notificationEventId)
            }
        }

        Box(modifier = Modifier.fillMaxSize()) {
            ColorfulWaveBackdrop(
                modifier = Modifier.fillMaxSize(),
                intensity = 0.92f
            )
            Scaffold(
            containerColor = Color.Transparent,
            topBar = {
                if (showMainShell) {
                    TopAppBar(
                        title = {
                            Text(
                                routeTitleFor(currentRoute),
                                style = MaterialTheme.typography.titleLarge
                            )
                        },
                        colors = TopAppBarDefaults.topAppBarColors(
                            containerColor = Color.Transparent,
                            titleContentColor = MaterialTheme.colorScheme.onBackground
                        )
                    )
                }
            },
            bottomBar = {
                if (showMainShell) {
                    CompositionLocalProvider(
                        LocalRippleConfiguration provides RippleConfiguration(color = palette.brand)
                    ) {
                        NavigationBar(
                            modifier = Modifier
                                .navigationBarsPadding()
                                .testTag("primary-navigation-bar"),
                            containerColor = Color.White.copy(alpha = 0.04f),
                            contentColor = palette.ink,
                            tonalElevation = 0.dp
                        ) {
                        val pendingApprovalCount = pendingApprovalNavigationCount(approvalsState)
                        primaryRoutes.forEach { route ->
                            NavigationBarItem(
                                selected = primaryRouteFor(currentRoute) == route,
                                onClick = {
                                    when {
                                        route == Route.Home -> {
                                            // Always return directly to the Home root without saving/restoring
                                            // child detail routes (ApprovalDetail / Diff) on top of Home.
                                            val popped = navController.popBackStack(Route.Home.value, inclusive = false)
                                            if (!popped) {
                                                navController.navigate(Route.Home.value) {
                                                    launchSingleTop = true
                                                    popUpTo(Route.Home.value) { inclusive = true; saveState = false }
                                                    restoreState = false
                                                }
                                            }
                                        }
                                        shouldPopBackToInbox(currentRoute, route) -> {
                                            val popped = navController.popBackStack(Route.Inbox.value, inclusive = false)
                                            if (!popped) {
                                                navController.navigate(Route.Inbox.value) {
                                                    launchSingleTop = true
                                                    popUpTo(Route.Home.value) { inclusive = false; saveState = false }
                                                    restoreState = false
                                                }
                                            }
                                        }
                                        else -> {
                                            navController.navigate(route.value) {
                                                launchSingleTop = true
                                                popUpTo(Route.Home.value) { inclusive = false; saveState = false }
                                                restoreState = false
                                            }
                                        }
                                    }
                                },
                                label = { Text(route.label) },
                                colors = NavigationBarItemDefaults.colors(
                                    selectedIconColor = palette.brand,
                                    selectedTextColor = palette.brand,
                                    indicatorColor = palette.brand.copy(alpha = 0.22f),
                                    unselectedIconColor = palette.inkMuted,
                                    unselectedTextColor = palette.inkMuted
                                ),
                                icon = {
                                    val icon = primaryRouteIcon(route.value)
                                    if (route == Route.Inbox && pendingApprovalCount > 0) {
                                        BadgedBox(
                                            badge = {
                                                Badge(modifier = Modifier.testTag("approval-navigation-badge")) {
                                                    Text(
                                                        text = if (pendingApprovalCount > 99) "99+" else pendingApprovalCount.toString(),
                                                        modifier = Modifier.semantics {
                                                            contentDescription = "$pendingApprovalCount pending approvals"
                                                        }
                                                    )
                                                }
                                            }
                                        ) {
                                            Icon(
                                                imageVector = icon,
                                                contentDescription = "Approvals, $pendingApprovalCount pending"
                                            )
                                        }
                                    } else {
                                        Icon(imageVector = icon, contentDescription = null)
                                    }
                                }
                            )
                        }
                        }
                    }
                }
            }
        ) { padding ->
            androidx.compose.foundation.layout.Box(
                modifier = Modifier
                    .padding(padding)
                    .background(Color.Transparent)
            ) {
                NavHost(navController = navController, startDestination = Route.Auth.value) {
                    composable(Route.Auth.value) { AuthScreen(viewModel = authViewModel) }
                    composable(Route.Home.value) {
                        HomeScreen(
                            onApprovalSelected = { approval ->
                                approvalsViewModel.openApprovalById(approval.id)
                                navController.navigate(Route.ApprovalDetail.value)
                            },
                            onOpenConnect = {
                                navController.navigate(Route.Connectors.value) {
                                    launchSingleTop = true
                                }
                            },
                            onOpenApprovals = {
                                val popped = navController.popBackStack(Route.Inbox.value, inclusive = false)
                                if (!popped) {
                                    navController.navigate(Route.Inbox.value) {
                                        launchSingleTop = true
                                        popUpTo(Route.Home.value) { inclusive = false; saveState = false }
                                        restoreState = false
                                    }
                                }
                            },
                            onOpenProjects = {
                                navController.navigate(Route.Projects.value) {
                                    launchSingleTop = true
                                }
                            },
                            onOpenActivity = {
                                navController.navigate(Route.Audit.value) {
                                    launchSingleTop = true
                                }
                            }
                        )
                    }
                    composable(Route.Projects.value) { ProjectsScreen() }
                    composable(Route.WorkOrders.value) { WorkOrdersScreen() }
                    composable(Route.Command.value) {
                        CommandChatScreen(
                            onOpenWorkOrders = {
                                navController.navigate(Route.WorkOrders.value) { launchSingleTop = true }
                            }
                        )
                    }
                    composable(Route.Inbox.value) {
                        ApprovalInboxScreen(
                            viewModel = approvalsViewModel,
                            onApprovalSelected = { approval ->
                                approvalsViewModel.selectApproval(approval)
                                navController.navigate(Route.ApprovalDetail.value)
                            }
                        )
                    }
                    composable(Route.AgentTasks.value) {
                        AgentTasksScreen(
                            deepLinkTaskId = (notificationDeepLink as? NotificationDeepLink.AgentTask)?.entityId,
                            onOpenApproval = { linkedApprovalId ->
                                approvalsViewModel.openApprovalById(linkedApprovalId)
                                navController.navigate(Route.ApprovalDetail.value)
                            }
                        )
                    }
                    composable(Route.AgentRuns.value) { AgentRunsScreen() }
                    composable(
                        route = Route.AgentAccess.value,
                        arguments = listOf(navArgument("provider") { type = NavType.StringType })
                    ) { AgentAccessScreen() }
                    composable(Route.Connectors.value) {
                        ConnectorsScreen(
                            onOpenAgentAccess = { provider ->
                                navController.navigate(Route.AgentAccess.forProvider(provider)) {
                                    launchSingleTop = true
                                }
                            }
                        )
                    }
                    composable(Route.MCPQueue.value) {
                        MCPQueueScreen(
                            viewModel = mcpQueueViewModel,
                            onOpenApproval = { linkedApprovalId ->
                                approvalsViewModel.openApprovalById(linkedApprovalId)
                                navController.navigate(Route.ApprovalDetail.value)
                            }
                        )
                    }
                    composable(Route.Account.value) {
                        AuthScreen(
                            viewModel = authViewModel,
                            onLogoutRequested = ::requestLogoutConfirmation
                        )
                    }
                    composable(Route.Ops.value) { RuntimeReadinessScreen() }
                    composable(Route.Tests.value) { TestRunsScreen() }
                    composable(Route.Audit.value) { AuditTrailScreen() }
                    composable(Route.Diff.value) { DiffViewerScreen(viewModel = approvalsViewModel) }
                    composable(Route.ApprovalDetail.value) {
                        ApprovalDetailScreen(
                            viewModel = approvalsViewModel,
                            onOpenDiff = { navController.navigate(Route.Diff.value) },
                            onDecisionSubmitted = {
                                mcpQueueViewModel.refresh()
                                val popped = navController.popBackStack(Route.Inbox.value, inclusive = false)
                                if (!popped) {
                                    navController.navigate(Route.Inbox.value) {
                                        launchSingleTop = true
                                        popUpTo(Route.Home.value) { inclusive = false; saveState = false }
                                        restoreState = false
                                    }
                                }
                            }
                        )
                    }
                }
            }
            }
        }
    }
}

internal fun shouldShowLogoutConfirmationOnBack(
    authenticated: Boolean,
    sessionChecked: Boolean,
    currentRoute: String,
    dialogVisible: Boolean
): Boolean = authenticated && sessionChecked && currentRoute == Route.Home.value && !dialogVisible

/** Never badge the app bar from a loading, stale, or failed approval snapshot. */
internal fun pendingApprovalNavigationCount(state: ApprovalsUiState): Int {
    if (state.loading || state.refreshing || state.hasError) return 0
    return filterApprovalsForInbox(state.approvals, ApprovalInboxSection.NEEDS_REVIEW).size
}

internal fun primaryRouteIcon(route: String): ImageVector = when (route) {
    Route.Home.value -> Icons.Filled.Home
    Route.Inbox.value -> Icons.Filled.Notifications
    Route.Connectors.value -> ConnectLinkIcon
    Route.Account.value -> Icons.Filled.AccountCircle
    else -> Icons.Filled.Home
}

/** A small local link glyph keeps the Connect destination semantic without pulling in the
 * much larger optional Material extended icon artifact. */
internal val ConnectLinkIcon: ImageVector = ImageVector.Builder(
    name = "ConnectLink",
    defaultWidth = 24.dp,
    defaultHeight = 24.dp,
    viewportWidth = 24f,
    viewportHeight = 24f
).apply {
    path(fill = SolidColor(Color.Black)) {
        moveTo(3.9f, 12f)
        curveTo(3.9f, 10.84f, 4.84f, 9.9f, 6f, 9.9f)
        horizontalLineTo(10f)
        verticalLineTo(8f)
        horizontalLineTo(6f)
        curveTo(3.79f, 8f, 2f, 9.79f, 2f, 12f)
        reflectiveCurveToRelative(1.79f, 4f, 4f, 4f)
        horizontalLineToRelative(4f)
        verticalLineToRelative(-1.9f)
        horizontalLineTo(6f)
        curveTo(4.84f, 14.1f, 3.9f, 13.16f, 3.9f, 12f)
        close()
        moveTo(8f, 13f)
        horizontalLineToRelative(8f)
        verticalLineToRelative(-2f)
        horizontalLineTo(8f)
        verticalLineToRelative(2f)
        close()
        moveTo(18f, 8f)
        horizontalLineTo(14f)
        verticalLineTo(9.9f)
        horizontalLineTo(18f)
        curveTo(19.16f, 9.9f, 20.1f, 10.84f, 20.1f, 12f)
        reflectiveCurveTo(19.16f, 14.1f, 18f, 14.1f)
        horizontalLineTo(14f)
        verticalLineTo(16f)
        horizontalLineTo(18f)
        curveTo(20.21f, 16f, 22f, 14.21f, 22f, 12f)
        reflectiveCurveTo(20.21f, 8f, 18f, 8f)
        close()
    }
}.build()

internal fun releaseOneNotificationDestination(link: NotificationDeepLink?): Route? =
    when (link) {
        is NotificationDeepLink.ApprovalRequest -> Route.ApprovalDetail
        is NotificationDeepLink.AgentTask,
        is NotificationDeepLink.Unknown,
        null -> null
    }
