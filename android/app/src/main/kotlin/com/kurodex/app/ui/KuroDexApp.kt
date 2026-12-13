package com.kurodex.app.ui

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.CompareArrows
import androidx.compose.material.icons.automirrored.rounded.MenuBook
import androidx.compose.material.icons.rounded.CatchingPokemon
import androidx.compose.material.icons.rounded.Groups
import androidx.compose.material.icons.rounded.TaskAlt
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Snackbar
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import com.kurodex.app.R
import com.kurodex.app.ui.screens.CompareScreen
import com.kurodex.app.ui.screens.MoreHubScreen
import com.kurodex.app.ui.screens.PokedexScreen
import com.kurodex.app.ui.screens.TeamBuilderScreen
import com.kurodex.app.ui.screens.TrackerScreen
import com.kurodex.app.ui.theme.CarbonBg
import com.kurodex.app.ui.theme.CarbonCard
import com.kurodex.app.ui.theme.CarbonSurface
import com.kurodex.app.ui.theme.CrimsonAccent
import com.kurodex.app.ui.theme.CrimsonDarkBg
import com.kurodex.app.ui.theme.TextPrimary
import com.kurodex.app.ui.theme.TextSecondary

private data class NavItem(
    val tab: KuroTab,
    val label: String,
    val icon: ImageVector,
)

@Composable
fun KuroDexApp(
    viewModel: KuroDexViewModel = viewModel(),
) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    val s = state.strings
    val snackbarHostState = remember { SnackbarHostState() }

    val navItems = remember(s) {
        listOf(
            NavItem(KuroTab.POKEDEX, s.navPokedex, Icons.Rounded.CatchingPokemon),
            NavItem(KuroTab.TEAM, s.navTeams, Icons.Rounded.Groups),
            NavItem(KuroTab.COMPARE, s.navCompare, Icons.AutoMirrored.Rounded.CompareArrows),
            NavItem(KuroTab.TRACKER, s.navTracker, Icons.Rounded.TaskAlt),
            NavItem(KuroTab.MORE, s.navMore, Icons.AutoMirrored.Rounded.MenuBook),
        )
    }

    LaunchedEffect(state.snackbarMessage) {
        val msg = state.snackbarMessage ?: return@LaunchedEffect
        snackbarHostState.showSnackbar(msg)
        viewModel.clearSnackbar()
    }

    if (state.isInitializing) {
        KuroSplashLoading(loadingText = s.splashLoading)
        return
    }

    if (state.initError != null) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .background(CarbonBg)
                .padding(24.dp),
            contentAlignment = Alignment.Center,
        ) {
            Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(s.initErrorTitle, style = MaterialTheme.typography.titleLarge, color = CrimsonAccent)
                Text(state.initError.orEmpty(), style = MaterialTheme.typography.bodyMedium, color = TextSecondary)
            }
        }
        return
    }

    val hideBottomBar = state.activeTab == KuroTab.POKEDEX && state.detail != null

    Scaffold(
        containerColor = CarbonBg,
        snackbarHost = {
            SnackbarHost(hostState = snackbarHostState) { data ->
                Snackbar(
                    snackbarData = data,
                    containerColor = CarbonCard,
                    contentColor = TextPrimary,
                    actionColor = CrimsonAccent,
                )
            }
        },
        bottomBar = {
            if (!hideBottomBar) {
                NavigationBar(
                    containerColor = CarbonSurface,
                    contentColor = TextPrimary,
                    tonalElevation = 0.dp,
                ) {
                    navItems.forEach { item ->
                        val selected = state.activeTab == item.tab
                        NavigationBarItem(
                            selected = selected,
                            onClick = { viewModel.selectTab(item.tab) },
                            icon = { Icon(item.icon, contentDescription = item.label) },
                            label = { Text(item.label, maxLines = 1) },
                            colors = NavigationBarItemDefaults.colors(
                                selectedIconColor = Color.White,
                                selectedTextColor = CrimsonAccent,
                                indicatorColor = CrimsonAccent,
                                unselectedIconColor = TextSecondary,
                                unselectedTextColor = TextSecondary,
                            ),
                        )
                    }
                }
            }
        },
    ) { innerPadding ->
        when (state.activeTab) {
            KuroTab.POKEDEX -> PokedexScreen(state, viewModel, innerPadding)
            KuroTab.TEAM -> TeamBuilderScreen(state, viewModel, innerPadding)
            KuroTab.COMPARE -> CompareScreen(state, viewModel, innerPadding)
            KuroTab.TRACKER -> TrackerScreen(state, viewModel, innerPadding)
            KuroTab.MORE -> MoreHubScreen(state, viewModel, innerPadding)
        }
    }
}

@Composable
private fun KuroSplashLoading(loadingText: String) {
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(CarbonBg),
        contentAlignment = Alignment.Center,
    ) {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center,
        ) {
            Image(
                painter = painterResource(id = R.drawable.kurodex_logo),
                contentDescription = "KuroDex",
                modifier = Modifier
                    .size(96.dp)
                    .clip(RoundedCornerShape(22.dp)),
            )
            Spacer(Modifier.height(16.dp))
            Text("KuroDex", style = MaterialTheme.typography.headlineSmall, color = TextPrimary)
            Spacer(Modifier.height(6.dp))
            Text(
                text = loadingText,
                style = MaterialTheme.typography.bodyMedium,
                color = TextSecondary,
            )
            Spacer(Modifier.height(20.dp))
            CircularProgressIndicator(
                color = CrimsonAccent,
                trackColor = CrimsonDarkBg,
                modifier = Modifier.size(32.dp),
            )
        }
    }
}
